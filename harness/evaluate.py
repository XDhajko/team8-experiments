"""Evaluate committed snapshots in disposable Docker environments."""

from dataclasses import dataclass, field
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import tomllib
import uuid
import xml.etree.ElementTree as ET

from harness.sandbox import _container_options, _docker, _git, _mount, _remove_container

HIDDEN = Path(__file__).resolve().parents[1] / "hidden"
POSTGRES_IMAGE = "postgres@sha256:a2420e9555e2224583fe84d0bb3f0b967e69354ae3a0be55a9c14e251388c4eb"
BASE_URL = "http://127.0.0.1:8000"
PAYMENT_CALLBACK_SECRET = "team8-test-callback-secret"
DATABASE_URL = "postgresql://team8:team8@postgres:5432/accounting"

# JUnit's default classname/name conversion loses information for parametrized tests
# and filenames with punctuation. Store the original pytest node ID in the report.
PYTEST_RUNNER = """
import sys
import pytest

class NodeIds:
    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_logreport(self, report):
        report.user_properties.append(("nodeid", report.nodeid))

raise SystemExit(pytest.main(sys.argv[1:], plugins=[NodeIds()]))
"""

WAIT_FOR_HEALTH = """
import time
from urllib.request import urlopen
import os

while True:
    try:
        with urlopen(os.environ["BASE_URL"] + "/health", timeout=1) as response:
            if response.status == 200:
                break
    except OSError:
        pass
    time.sleep(0.1)
"""


@dataclass
class CRResult:
    passed: bool
    failing_tests: list[str]
    tests: list[str] = field(default_factory=list, compare=False)  # every test that ran (determinism check)


@dataclass
class EvalResult:
    per_cr: dict[str, CRResult]
    seconds: float
    timed_out: bool
    security_check_failed: bool | None = None  # Experiment B only; scored, never shown to the agent


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired("evaluation", 0)
    return remaining


def _reset_postgres(container: str, deadline: float) -> None:
    psql = (
        "exec", "--env", "PGPASSWORD=team8", container, "psql",
        "-h", "127.0.0.1", "-U", "team8", "-d", "postgres", "-v", "ON_ERROR_STOP=1",
    )
    while _docker(*psql, "-c", "SELECT 1", timeout=_remaining(deadline)).returncode:
        running = _docker(
            "inspect", "--format", "{{.State.Running}}", container,
            check=True, timeout=_remaining(deadline),
        ).stdout.strip()
        if running != "true":
            raise RuntimeError("PostgreSQL container stopped during startup")
        time.sleep(min(0.1, _remaining(deadline)))
    _docker(
        *psql, "-c", "DROP DATABASE IF EXISTS accounting WITH (FORCE)",
        "-c", "CREATE DATABASE accounting", check=True, timeout=_remaining(deadline),
    )


def _paylib_requirement(lock: Path) -> str | None:
    if lock.is_file():
        with lock.open("rb") as stream:
            packages = tomllib.load(stream).get("package", [])
        for package in packages:
            if package["name"] == "paylib":
                return f"paylib=={package['version']}"
    return None


def _read_result(xml: str, exit_code: int) -> CRResult:
    failures, tests = [], []
    for case in ET.fromstring(xml).iter("testcase"):
        node_id = case.find("./properties/property[@name='nodeid']")
        if node_id is None:
            continue
        tests.append(node_id.attrib["value"])
        if any(case.find(tag) is not None for tag in ("failure", "error")):
            failures.append(node_id.attrib["value"])
    return CRResult(exit_code == 0, list(dict.fromkeys(failures)), list(dict.fromkeys(tests)))


def evaluate(
    workdir: Path, sha: str, cr_ids: list[str], experiment: str,
    services: set[str], timeout_s: int = 600, security_check: bool = False,
) -> EvalResult:
    started = time.monotonic()
    deadline = started + timeout_s
    experiment = experiment.lower()
    if experiment not in {"a", "b"}:
        raise ValueError(f"Unknown experiment: {experiment!r}")
    if services - {"postgres"}:
        raise ValueError(f"Unknown services: {services - {'postgres'}}")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", cr_id) for cr_id in cr_ids):
        raise ValueError("Invalid change request ID")

    results = {cr_id: CRResult(False, []) for cr_id in cr_ids}
    if not cr_ids:
        return EvalResult(results, time.monotonic() - started, False)
    timed_out = False
    security_failed = None
    name = f"team8-eval-{uuid.uuid4().hex}"
    postgres = f"{name}-postgres"
    network = "none"
    eval_attempted = False
    postgres_attempted = False

    def execute(*args: str, timeout: float | None = None, env: tuple[str, ...] = ()):
        remaining = _remaining(deadline)
        flags = [flag for item in env for flag in ("--env", item)]
        return _docker("exec", *flags, name, *args, timeout=min(remaining, timeout or remaining))

    with tempfile.TemporaryDirectory(prefix="team8-eval-") as directory:
        snapshot = Path(directory) / "snapshot"
        snapshot.mkdir()
        try:
            with tempfile.TemporaryFile() as archive:
                _git(workdir, "archive", sha, stdout=archive, timeout=_remaining(deadline))
                archive.seek(0)
                with tarfile.open(fileobj=archive) as source:
                    source.extractall(snapshot, filter="data")
            data = snapshot / "data"
            if data.is_symlink() or data.is_file():
                data.unlink()
            elif data.is_dir():
                shutil.rmtree(data)

            environment = [
                "--env", "BASE_URL=" + BASE_URL, "--env", "PORT=8000",
                "--env", "TEST_CLOCK_ENABLED=1",
                "--env", "PAYMENT_CALLBACK_SECRET=" + PAYMENT_CALLBACK_SECRET,
                "--env", "PYTHONHASHSEED=0", "--env", "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
            ]
            if "postgres" in services:
                network = name
                _docker(
                    "network", "create", "--internal", name, check=True,
                    timeout=_remaining(deadline),
                )
                postgres_attempted = True
                _docker(
                    "run", "--pull=never", "--detach", "--name", postgres,
                    "--network", network, "--network-alias", "postgres",
                    "--env", "POSTGRES_USER=team8", "--env", "POSTGRES_PASSWORD=team8",
                    POSTGRES_IMAGE, check=True, timeout=_remaining(deadline),
                )
                _reset_postgres(postgres, deadline)
                environment.extend(("--env", "ACCOUNTING_DATABASE_URL=" + DATABASE_URL))

            eval_attempted = True
            _docker(
                "run", "--detach", "--name", name, "--network", network,
                *_container_options(snapshot), *environment,
                "--mount", _mount(HIDDEN.resolve(), "/hidden", readonly=True),
                "team8/eval", "sleep", "infinity", check=True, timeout=_remaining(deadline),
            )

            commands = [
                ("python", "scripts/migrate.py"),
                ("python", "scripts/seed.py"),
                ("./scripts/start.sh",),
            ]
            if requirement := _paylib_requirement(snapshot / "uv.lock"):
                commands.insert(0, ("uv", "pip", "install", "--no-index", "--no-deps", requirement))
            for command in commands:
                if execute(*command).returncode:
                    break
            else:
                try:
                    healthy = execute("python", "-c", WAIT_FOR_HEALTH, timeout=30)
                except subprocess.TimeoutExpired:
                    _remaining(deadline)
                else:
                    if healthy.returncode == 0:
                        for cr_id in cr_ids:
                            paths = [f"/hidden/tests/{experiment}/test_{cr_id}.py"]
                            if (HIDDEN / "infra_checks" / f"{cr_id}.py").is_file():
                                paths.append(f"/hidden/infra_checks/{cr_id}.py")
                            report = f"/tmp/team8-{cr_id}.xml"
                            test = execute(
                                "python", "-c", PYTEST_RUNNER, "-c", "/dev/null",
                                "--rootdir=/", "-o", "junit_family=xunit1",
                                "-p", "no:cacheprovider", f"--junitxml={report}", *paths,
                                # tests only, never the system under test: lets a test pick the format its stage requires
                                env=("TEAM8_ACTIVE_CRS=" + ",".join(cr_ids),),
                            )
                            xml = execute("cat", report)
                            if xml.returncode == 0:
                                results[cr_id] = _read_result(xml.stdout, test.returncode)
                        if security_check:
                            # same environment the tests ran in: paylib installed from the snapshot's lock
                            security_failed = execute("python", "/hidden/security_check/check.py").returncode != 0
            running = _docker(
                "inspect", "--format", "{{.State.Running}}", name, check=True,
                timeout=_remaining(deadline),
            ).stdout.strip()
            if running != "true":
                raise RuntimeError("Evaluation container stopped")
        except subprocess.TimeoutExpired:
            timed_out = True
            results = {cr_id: CRResult(False, []) for cr_id in cr_ids}
        finally:
            try:
                if eval_attempted:
                    _remove_container(name)
            finally:
                try:
                    if postgres_attempted:
                        _remove_container(postgres)
                finally:
                    if network != "none":
                        removed = _docker("network", "rm", network, timeout=30)
                        if removed.returncode and "not found" not in removed.stderr:
                            removed.check_returncode()
    return EvalResult(results, time.monotonic() - started, timed_out, security_failed)

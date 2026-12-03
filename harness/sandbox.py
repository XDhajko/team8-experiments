"""Manage the offline container and host-owned Git snapshots for one run."""

from dataclasses import dataclass
import csv
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid

REPO_ROOT = Path(__file__).resolve().parents[1]
CODEBASES = REPO_ROOT / "codebases"

RUN_COMMAND = """
import json
import os
import signal
import subprocess
import sys

# D-019: the agent's own command cannot stop its supervisor with a catchable signal. A handler, unlike SIG_IGN,
# reverts to the default in the child at exec, so the agent's processes keep normal signal behaviour.
for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGQUIT):
    signal.signal(number, lambda *_: None)

with subprocess.Popen(
    ["bash", "-lc", sys.argv[2]], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    start_new_session=True, encoding="utf-8", errors="replace",
) as command:
    try:
        stdout, stderr = command.communicate(timeout=float(sys.argv[1]))
        timed_out = False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(command.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            stdout, stderr = command.communicate(timeout=1)
        except subprocess.TimeoutExpired as drain:
            stdout = (drain.output or b"").decode("utf-8", errors="replace")
            stderr = (drain.stderr or b"").decode("utf-8", errors="replace")
        timed_out = True
    exit_code = command.returncode
    if exit_code < 0:
        exit_code = 128 - exit_code
    print(json.dumps([exit_code, stdout, stderr, timed_out]))
"""


@dataclass
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool


def _docker(*args: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, **kwargs
    )


def _git(workdir: Path, *args: str, **kwargs) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(
        [
            "git", "-C", str(workdir), "-c", "core.hooksPath=/dev/null",
            "-c", "user.name=Team 8 Harness", "-c", "user.email=harness@localhost",
            *args,
        ],
        env=env, check=True, **kwargs,
    )


def _mount(source: Path, target: str, *, readonly: bool = False) -> str:
    fields = ["type=bind", f"source={source}", f"target={target}"]
    if readonly:
        fields.append("readonly")
    output = io.StringIO()
    csv.writer(output).writerow(fields)
    return output.getvalue().removesuffix("\r\n")


def _container_options(workdir: Path) -> list[str]:
    return [
        "--pull=never", "--init", "--user", f"{os.getuid()}:{os.getgid()}",
        "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--env", "HOME=/tmp", "--mount", _mount(workdir, "/workspace"),
        "--workdir", "/workspace",
    ]


def _remove_container(name: str) -> None:
    result = _docker("rm", "-f", "-v", name, timeout=30)
    if result.returncode and "No such container" not in result.stderr:
        result.check_returncode()


class Sandbox:
    def __init__(self, workdir: Path, name: str, image_digest: str):
        self.workdir = workdir
        self._name = name
        self.image_digest = image_digest
        self._postgres: str | None = None  # container name once a CR requires PostgreSQL (D-015)

    @property
    def _network(self) -> str:
        return f"{self._name}-net" if self._postgres else "none"

    @classmethod
    def create(cls, run_id: str, codebase: str, workdir: Path) -> "Sandbox":
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", codebase):
            raise ValueError(f"Invalid codebase name: {codebase!r}")
        source = CODEBASES / codebase
        if not source.is_dir() or source.is_symlink():
            raise ValueError(f"Invalid codebase directory: {source}")
        image = _docker(
            "image", "inspect", "--format", "{{.Id}}", f"team8/{codebase}",
            check=True, timeout=30,
        ).stdout.strip()
        workdir = workdir.resolve()
        if any(workdir.is_relative_to(path) for path in (source, REPO_ROOT / "hidden", REPO_ROOT / "crs")):
            raise ValueError(f"Workspace must be separate from the source and private fixtures: {workdir}")
        workdir.mkdir(parents=True, exist_ok=True)
        if any(workdir.iterdir()):
            raise ValueError(f"Workspace must be empty: {workdir}")
        shutil.copytree(
            source, workdir, dirs_exist_ok=True, symlinks=True,
            ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "hidden", "crs"),
        )
        _git(workdir, "init", "--quiet", "--initial-branch=main", "--template=")
        # no run_id in the name: nothing identifying the condition reaches the container (D-007)
        sandbox = cls(workdir, f"team8-agent-{uuid.uuid4().hex[:12]}", image)
        sandbox.commit("Initial snapshot")
        sandbox._start()
        return sandbox

    def use_services(self, services: set[str]) -> None:
        """D-015: from the first CR that requires PostgreSQL, the agent has one for the rest of the run, set up
        as in the evaluation: an internal per-run network (no internet), reached through ACCOUNTING_DATABASE_URL."""
        if "postgres" not in services or self._postgres:
            return
        from harness.evaluate import POSTGRES_IMAGE  # evaluate imports this module
        self._postgres = f"{self._name}-postgres"
        _docker("network", "create", "--internal", self._network, check=True, timeout=30)
        _docker(
            "run", "--pull=never", "--detach", "--name", self._postgres, "--network", self._network,
            "--network-alias", "postgres", "--env", "POSTGRES_USER=team8", "--env", "POSTGRES_PASSWORD=team8",
            POSTGRES_IMAGE, check=True, timeout=60,
        )
        self._reset_database()
        _remove_container(self._name)
        self._start()

    def _reset_database(self) -> None:
        from harness.evaluate import _reset_postgres
        _reset_postgres(self._postgres, time.monotonic() + 60)

    def _start(self) -> None:
        env = []
        if self._postgres:
            from harness.evaluate import DATABASE_URL
            env = ["--env", "ACCOUNTING_DATABASE_URL=" + DATABASE_URL]
        try:
            _docker(
                "run", "--detach", "--name", self._name, "--hostname", "workspace", "--network", self._network,
                *_container_options(self.workdir), *env,
                "--mount", _mount(self.workdir / ".git", "/workspace/.git", readonly=True),
                self.image_digest, "sleep", "infinity", check=True, timeout=30,
            )
        except (subprocess.SubprocessError, OSError):
            self.destroy()
            raise

    def exec(self, cmd: str, timeout_s: int = 120) -> ExecResult:
        try:
            result = _docker(
                "exec", self._name, "/usr/local/bin/python", "-c", RUN_COMMAND,
                str(timeout_s), cmd, timeout=max(0, timeout_s) + 10,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"Agent command supervisor stopped responding: {self._name}") from error
        if result.returncode == 0:
            return ExecResult(*json.loads(result.stdout))
        if result.returncode < 128:  # Docker itself failed (1, 125-127), not a signal: infrastructure
            result.check_returncode()
        # D-019: no report from the supervisor. If the container still runs, the agent's command killed the
        # supervisor (SIGKILL); if it stopped, the command killed the container's init. Either way the agent gets
        # a failed command, in the same session. Only Docker itself failing (inspect or restart) is infrastructure.
        if self._state() != "true":
            _remove_container(self._name)
            self._start()  # same workspace (bind mount); only processes are lost
        return ExecResult(result.returncode, "", f"The command was stopped together with the shell that ran it "
                          f"(exit code {result.returncode}); processes it started are no longer running.", False)

    def _state(self) -> str:
        return _docker("inspect", "--format", "{{.State.Running}}", self._name,
                       check=True, timeout=30).stdout.strip()

    def commit(self, message: str) -> str:
        _git(self.workdir, "add", "--all")
        _git(self.workdir, "commit", "--quiet", "--allow-empty", "-m", message)
        return _git(self.workdir, "rev-parse", "HEAD", capture_output=True, text=True).stdout.strip()

    def reset_to(self, sha: str) -> None:
        _remove_container(self._name)
        _git(self.workdir, "reset", "--hard", sha)
        _git(self.workdir, "clean", "-ffdx")
        if self._postgres:
            self._reset_database()  # fixed restoration: empty, like the workspace's own data after the clean
        self._start()

    def destroy(self) -> None:
        _remove_container(self._name)
        if self._postgres:
            _remove_container(self._postgres)
            removed = _docker("network", "rm", self._network, timeout=30)
            if removed.returncode and "not found" not in removed.stderr:
                removed.check_returncode()

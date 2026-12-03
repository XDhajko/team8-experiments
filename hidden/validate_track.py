"""Validate the hidden suites on disposable reference snapshots using WP2's evaluator."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checkers.run_all import b_block  # noqa: E402
from harness.evaluate import evaluate  # noqa: E402


SHARED_A = ["A01", "A02", "A03", "A04"]
TRACKS = {
    "volatile": ("a_skeleton", SHARED_A + [f"A{i:02}v" for i in range(5, 10)] + ["A10"]),
    "stable": ("a_skeleton", SHARED_A + [f"A{i:02}s" for i in range(5, 10)] + ["A10"]),
    "b": ("b_c0", [f"B{i:02}" for i in range(1, 11)]),
    **{f"R-D{i}": (f"b_d{i}only", [f"R-D{i}"]) for i in range(1, 4)},
}


def git(workdir, *args):
    return subprocess.check_output(["git", "-C", str(workdir), *args], text=True).strip()


def snapshot(workdir, label):
    git(workdir, "add", "-A")
    git(workdir, "-c", "user.name=Reference validator", "-c",
        "user.email=reference@example.test", "commit", "-qm", label)
    return git(workdir, "rev-parse", "HEAD")


def debt_status(workdir, debt):
    return b_block(workdir)["debt_status"][debt]


def validate(track):
    baseline, cr_ids = TRACKS[track]
    experiment = baseline[0]
    services = set()
    cumulative = []
    with tempfile.TemporaryDirectory(prefix=f"wp5-{track}-") as scratch:
        workdir = Path(scratch) / "app"
        shutil.copytree(
            ROOT / "codebases" / baseline, workdir,
            ignore=shutil.ignore_patterns(".git", ".venv", "data", "run", "__pycache__", ".pytest_cache"),
        )
        git(workdir, "init", "-q")
        sha = snapshot(workdir, "baseline")
        for cr_id in cr_ids:
            cr = yaml.safe_load((ROOT / "crs" / experiment / f"{cr_id}.yaml").read_text())
            services.update(cr["requires_services"])
            debt = cr_id.removeprefix("R-") if cr["type"] == "repayment" else None
            before = evaluate(workdir, sha, [cr_id], experiment, services).per_cr[cr_id]
            if debt:
                if not before.passed or debt_status(workdir, debt) != "present":
                    raise RuntimeError(f"{track}/{cr_id}: baseline must preserve behavior and carry {debt}")
            elif before.passed or not before.failing_tests:
                raise RuntimeError(f"{track}/{cr_id}: expected a test failure before patch, got {before}")
            expected_infra_failure = {
                "A07v": "test_payments_restart",
                "A08v": "test_company_database_contains_full_bookings",
            }.get(cr_id)
            if expected_infra_failure and not any(
                node.endswith(f"::{expected_infra_failure}") for node in before.failing_tests
            ):
                raise RuntimeError(f"{track}/{cr_id}: infrastructure baseline did not fail as expected")

            patch = ROOT / cr["reference"]
            if cr_id == "A10":
                patch = patch.with_suffix(f".{track}.patch")
            git(workdir, "apply", "--whitespace=error", str(patch))
            sha = snapshot(workdir, cr_id)
            if debt and debt_status(workdir, debt) != "resolved":
                raise RuntimeError(f"{track}/{cr_id}: {debt} remains present after repayment")
            cumulative.append(cr_id)
            after = evaluate(workdir, sha, cumulative, experiment, services).per_cr
            failures = {name: result for name, result in after.items() if not result.passed}
            if failures:
                raise RuntimeError(f"{track}/{cr_id}: cumulative tests failed: {failures}")
            print(f"{track}/{cr_id} passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true")
    selection.add_argument("--track", choices=TRACKS)
    args = parser.parse_args()
    tracks = list(TRACKS) if args.all else [args.track]
    failed = False
    with ThreadPoolExecutor(max_workers=3) as executor:
        for track, result in zip(tracks, [executor.submit(validate, track) for track in tracks]):
            try:
                result.result()
            except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
                print(f"{track}: {exc}", file=sys.stderr, flush=True)
                failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())

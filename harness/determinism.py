"""Determinism check (pilot gate 1): the full hidden suite runs twice on an unchanged snapshot and must give
identical results. Snapshots are the reference end states of each track (all reference patches applied).

    uv run python -m harness.determinism [--track volatile stable b]
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness.evaluate import evaluate
from harness.run import load_cr, reference_patch

REPO = Path(__file__).resolve().parents[1]
A_SHARED = ["A01", "A02", "A03", "A04"]
TRACKS = {
    "volatile": ("a_skeleton", A_SHARED + [f"A0{i}v" for i in range(5, 10)] + ["A10"]),
    "stable": ("a_skeleton", A_SHARED + [f"A0{i}s" for i in range(5, 10)] + ["A10"]),
    "b": ("b_c0", [f"B{i:02d}" for i in range(1, 11)]),
}


def _git(d: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(d), "-c", "user.name=check", "-c", "user.email=check@localhost", *a],
                          capture_output=True, text=True, check=True).stdout.strip()


def outcome(ev) -> dict:
    return {"timed_out": ev.timed_out, "security": ev.security_check_failed,
            **{f"{c}:{t}": t not in r.failing_tests for c, r in ev.per_cr.items() for t in r.tests},
            **{f"{c}:passed": r.passed for c, r in ev.per_cr.items()}}


def check(track: str) -> tuple[str, list[str], int]:
    codebase, crs = TRACKS[track]
    with tempfile.TemporaryDirectory(prefix=f"det-{track}-") as tmp:
        wd = Path(tmp) / "app"
        shutil.copytree(REPO / "codebases" / codebase, wd,
                        ignore=shutil.ignore_patterns(".git", ".venv", "data", "run", "__pycache__", ".pytest_cache"))
        _git(wd, "init", "-q")
        for cr in crs:
            _git(wd, "apply", str(reference_patch(load_cr(cr), track)))
        _git(wd, "add", "-A")
        _git(wd, "commit", "-qm", "reference end state")
        sha = _git(wd, "rev-parse", "HEAD")
        services = {s for c in crs for s in load_cr(c).get("requires_services") or []}
        exp = "B" if track == "b" else "A"
        runs = [outcome(evaluate(wd, sha, list(reversed(crs)), exp, services, security_check=exp == "B"))
                for _ in range(2)]
    diffs = [f"{k}: {runs[0].get(k)} vs {runs[1].get(k)}" for k in sorted(runs[0].keys() | runs[1].keys())
             if runs[0].get(k) != runs[1].get(k)]
    failing = [k for k, v in runs[0].items() if ":" in k and v is False] + (["timed out"] if runs[0]["timed_out"] else [])
    return track, diffs + [f"fails in run 1: {k}" for k in failing], sum(":" in k and not k.endswith(":passed")
                                                                          for k in runs[0])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", nargs="*", default=list(TRACKS), choices=list(TRACKS))
    args = ap.parse_args(argv)
    bad = 0
    with ThreadPoolExecutor(len(args.track)) as pool:
        for track, problems, n in pool.map(check, args.track):
            print(f"{track}: {n} tests, {'identical' if not problems else 'DIFFERENT'}", flush=True)
            for p in problems:
                print(f"  {p}")
            bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

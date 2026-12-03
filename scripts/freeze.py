"""WP12 pre-registration freeze (D-013). Run on the server, from a clean tree, after the neutrality review.

    uv run python scripts/freeze.py            dry run: every check, manifest written to /tmp, nothing committed
    uv run python scripts/freeze.py --apply    the same, then commit prereg/manifest.json + prereg/PROTOCOL.md and tag
    uv run python scripts/freeze.py --verify   check the tree and images against the committed prereg/manifest.json

Checks, in order: clean tree; no key or .env file tracked; images rebuilt from this commit (harness/images/build.sh);
full test suite; WP5 fail-before/pass-after validation; determinism check. The manifest holds the SHA-256 of every
tracked file (itself excluded) and the image ids. Pushing the tag (server, GitHub) is done afterwards, by hand.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TAG = "prereg-2026-12-04"
MANIFEST = "prereg/manifest.json"
IMAGES = ["team8/base", "team8/eval", *(f"team8/{v}" for v in
          ["a_skeleton", "b_c0", "b_d1only", "b_d2only", "b_d3only", "b_cdebt"])]
CHECKS = {
    "images": ["bash", "harness/images/build.sh"],
    "tests": ["uv", "run", "pytest", "-q"],
    "wp5_validation": ["uv", "run", "python", "hidden/validate_track.py", "--all"],
    "determinism": ["uv", "run", "python", "-m", "harness.determinism"],
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def file_hashes(repo: Path) -> dict[str, str]:
    paths = sorted(p for p in git(repo, "ls-files", "-z").split("\0") if p and p != MANIFEST)
    return {p: hashlib.sha256((repo / p).read_bytes()).hexdigest() for p in paths}


def secrets(repo: Path) -> list[str]:
    tracked = [p for p in git(repo, "ls-files", "-z").split("\0") if p]
    bad = [p for p in tracked if Path(p).name == ".env" or p.endswith(".env") or "API-key-" in p]
    grep = subprocess.run(["git", "-C", str(repo), "grep", "-lIE", "sk-ant-[A-Za-z0-9_-]{20,}"], capture_output=True, text=True)
    return bad + grep.stdout.split()


def image_ids() -> dict[str, str]:
    sys.path.insert(0, str(REPO))
    from harness.evaluate import POSTGRES_IMAGE
    fmt = {**{i: "{{.Id}}" for i in IMAGES}, POSTGRES_IMAGE: "{{index .RepoDigests 0}} {{.Id}}"}
    return {i: subprocess.run(["docker", "image", "inspect", "--format", f, i], check=True,
                              capture_output=True, text=True).stdout.strip() for i, f in fmt.items()}


def verify(repo: Path, manifest: dict, images: dict | None = None) -> list[str]:
    now = file_hashes(repo)
    diffs = [f"changed: {p}" for p, h in manifest["files"].items() if now.get(p) != h]
    diffs += [f"added: {p}" for p in now.keys() - manifest["files"].keys()]
    if images is not None:
        diffs += [f"image differs: {i}" for i, d in manifest["images"].items() if images.get(i) != d]
    return diffs


def run_checks() -> dict[str, str]:
    results = {}
    for name, cmd in CHECKS.items():
        print(f"== {name}: {' '.join(cmd)}", flush=True)
        r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
        print("\n".join(tail), flush=True)
        results[name] = "pass" if r.returncode == 0 else f"FAIL (exit {r.returncode})"
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = ap.parse_args(argv)

    if args.verify:
        diffs = verify(REPO, json.loads((REPO / MANIFEST).read_text()), image_ids())
        print("\n".join(diffs) or f"tree and images match {MANIFEST}")
        return 1 if diffs else 0

    problems = []
    if dirty := git(REPO, "status", "--porcelain"):
        problems.append(f"tree not clean:\n{dirty}")
    if leaked := secrets(REPO):
        problems.append(f"key or .env tracked: {leaked}")
    if git(REPO, "tag", "-l", TAG).strip():
        problems.append(f"tag {TAG} exists already")
    checks = run_checks()
    problems += [f"check {k}: {v}" for k, v in checks.items() if v != "pass"]

    out = REPO if args.apply and not problems else Path(tempfile.mkdtemp(prefix="freeze-"))
    (out / "prereg").mkdir(exist_ok=True)
    shutil.copyfile(REPO / "docs/PROTOCOL.md", out / "prereg/PROTOCOL.md")
    commit = git(REPO, "rev-parse", "HEAD").strip()
    hashes = file_hashes(REPO)
    hashes["prereg/PROTOCOL.md"] = hashlib.sha256((out / "prereg/PROTOCOL.md").read_bytes()).hexdigest()
    manifest = {"tag": TAG, "checked_commit": commit, "checks": checks, "images": image_ids(), "files": hashes}
    (out / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"manifest: {out / MANIFEST} ({len(hashes)} files, {len(manifest['images'])} images)")

    if problems:
        print("NOT READY:\n- " + "\n- ".join(problems))
        return 1
    if not args.apply:
        print(f"dry run clean: --apply would commit the manifest on {commit[:10]} and tag {TAG}")
        return 0
    git(REPO, "add", MANIFEST, "prereg/PROTOCOL.md")
    git(REPO, "commit", "-qm", f"Pre-registration freeze: manifest and protocol (checks on {commit[:10]})")
    git(REPO, "tag", "-a", TAG, "-m", f"Team 8 pre-registration, {TAG}")
    print(f"tagged {TAG} at {git(REPO, 'rev-parse', 'HEAD').strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

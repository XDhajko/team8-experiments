"""Run a matrix (WP11): python -m harness.orchestrate matrices/pilot.yaml --parallel 10 [--mock]

One matrix row per worker process. Rows are executed as listed; finished runs (COMPLETE marker) are skipped, and an
interrupted run resumes at its first step without a log line. All workers share results/state/spend.jsonl; once it
reaches --spend-limit, every run stops before its next step (SpendPaused) and the command can simply be rerun.
Real runs read the key from harness/.env (gitignored, mode 600) into the client only: it is never put in the
environment, so no subprocess, container or worker tool can inherit it.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import jsonschema
import yaml

from harness.ledger import SpendPaused, spend_total
from harness.run import REPO, Run, RunBlocked, RunConfig

MATRIX_SCHEMA = json.loads((REPO / "contracts/run_matrix_schema.json").read_text())
KEY_FILE = REPO / "harness" / ".env"


def api_key(path: Path = KEY_FILE) -> str:
    for line in path.read_text().splitlines():
        name, _, value = line.removeprefix("export ").partition("=")
        if name.strip() == "ANTHROPIC_API_KEY" and value.strip():
            return value.strip().strip("'\"")
    raise SystemExit(f"ANTHROPIC_API_KEY not found in {path}")


def load_matrix(path: Path) -> list[dict]:
    rows = yaml.safe_load(path.read_text())
    jsonschema.validate(rows, MATRIX_SCHEMA)
    ids = [r["run_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate run_id in matrix")
    return rows


def _worker(row: dict, root: str, spend_limit: float, mock: bool) -> tuple[str, str]:
    client = None
    if not mock:
        import anthropic
        # 429/5xx backoff inside the SDK; what remains is InfraError (billing errors: BillingError, global pause)
        client = anthropic.Anthropic(api_key=api_key(), max_retries=8)
    cfg = RunConfig(root=Path(root), spend_limit=spend_limit, mock=mock, client=client)
    try:
        return row["run_id"], Run(row, cfg).execute()
    except SpendPaused as e:
        return row["run_id"], f"paused: {e}"
    except RunBlocked as e:
        return row["run_id"], f"blocked: {e}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("matrix", type=Path)
    ap.add_argument("--parallel", type=int, default=10)
    ap.add_argument("--mock", action="store_true", help="scripted fake model: no API calls, no cost")
    ap.add_argument("--dev", action="store_true", help="D-013 development runs (dev- ids): results under dev/")
    ap.add_argument("--spend-limit", type=float, default=90.0)
    ap.add_argument("--only", nargs="*", help="run_ids to execute (default: all)")
    args = ap.parse_args(argv)

    rows = load_matrix(args.matrix)
    if args.only:
        rows = [r for r in rows if r["run_id"] in set(args.only)]
    if {r["run_id"].startswith("dev-") for r in rows} - {args.dev}:
        raise SystemExit("--dev takes only dev- runs, and dev- runs need --dev")
    # mock and development results never mix with real ones
    root = REPO / "mock" if args.mock else REPO / "dev" if args.dev else REPO
    spend_file = RunConfig(root=root).spend_file
    todo = [r for r in rows if not (root / "results/state" / r["run_id"] / "COMPLETE").exists()]
    pause = root / "results/state/PAUSED"
    if pause.exists():  # rerunning is the resume after a top-up
        print(f"clearing earlier billing pause: {pause.read_text().strip()}", flush=True)
        pause.unlink()
    if not args.mock:
        api_key()  # fail fast, before any worker starts
    print(f"{len(rows)} runs, {len(rows) - len(todo)} complete, {len(todo)} to run; "
          f"spend so far ${spend_total(spend_file):.4f} of ${args.spend_limit:.2f}", flush=True)

    failed = 0
    with ProcessPoolExecutor(max_workers=args.parallel) as pool:
        futures = {pool.submit(_worker, r, str(root), args.spend_limit, args.mock): r["run_id"]
                   for r in todo}
        for fut in as_completed(futures):
            run_id = futures[fut]
            try:
                status = fut.result()[1]
            except Exception as e:  # a harness bug: report it, keep the other runs going
                status = f"error: {type(e).__name__}: {e}"
            failed += status != "complete"
            print(f"{run_id}: {status}", flush=True)
    print(f"done: {len(todo) - failed} complete, {failed} not; spend ${spend_total(spend_file):.4f}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

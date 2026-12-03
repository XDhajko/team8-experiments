# Lead handoff (Claude Code, team server)

You are the lead from BUILD_PLAN 7.1. Read `docs/PROTOCOL.md`, `docs/BUILD_PLAN.md` and `prereg/decisions.md` first.

## State on 3 Dec 2026, evening

- WP0 approved (D-002); CR texts approved (`f5ae0c8`); decisions D-001 to D-006 in `prereg/decisions.md`.
- Merged on main: WP1 agent loop, WP2 sandbox/evaluation, WP3 A skeleton, WP4 B codebases, WP5 hidden tests and reference patches, WP6 prompts, WP7 checkers, WP8 fidelity/taxonomy, WP9 analysis, WP10 model, WP11 orchestrator and matrices.
- Images: `harness/images/build.sh` (rebuild after any change under `codebases/`).

## Running

- Mock (no API, no cost): `uv run python -m harness.orchestrate matrices/pilot.yaml --mock --parallel 10`. Output under `mock/results/`.
- Real: `scripts/with_key.sh uv run python -m harness.orchestrate matrices/pilot.yaml --parallel 10 [--spend-limit 18]`. Output under `results/`: `<run_id>.jsonl` (one line per session), `transcripts/<run_id>/<n>.json`, `workspaces/`, `state/` (COMPLETE markers, pending infra attempts, `spend.jsonl`).
- Rerunning the same command resumes: finished runs are skipped, unfinished ones continue at their first step without a log line. `paused` = spend limit reached; `blocked` = second infrastructure error on one step (fix, then rerun within 12 h).
- Regenerate matrices only through `matrices/make_matrices.py` (a test checks they match).

## Server

- VM `team8-exp` (VMID 130 on the Proxmox/Ludus host hv1), Debian 13, x86_64, 16 vCPU, 32 GB RAM, 148 GB disk, LAN address 192.168.1.214 (DHCP). User `debian`, SSH key login only, passwordless sudo, member of `docker`.
- Installed: git, rsync, Docker (docker.io + docker-cli + buildx), uv (`~/.local/bin`). Claude Code and Codex: installed by the owner.
- `ANTHROPIC_API_KEY` lives in `~/.config/team8/anthropic.env` (mode 600), not exported in shells. Run anything that needs it through `scripts/with_key.sh <command>`, so Codex workers never inherit it. Pilot and test budget: $20 on the key. Use `--mock` until M2.
- Do not change anything on hv1 itself; it also runs other VMs and Ludus ranges.

## Next, in order

1. M2 (4 Dec 09:00, owner's go-ahead): one real Haiku run of 2 CRs; check cost, cache-read share (> 50% of input) and the request settings in the log.
2. Owner: approve prompts (`prompts/`, 4 Dec 12:00); teammates: neutrality review of `hidden/REVIEW.md` (14:00–17:00).
3. M3: full mock pilot clean, fidelity sheet generated from mock logs (19:00).
4. WP12: hash manifest, tag `prereg-2026-12-04`, export the protocol to `prereg/`.

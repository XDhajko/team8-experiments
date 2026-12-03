# Lead handoff (Claude Code, team server)

You are the lead from BUILD_PLAN 7.1. Read `docs/PROTOCOL.md`, `docs/BUILD_PLAN.md` and `prereg/decisions.md` first.

## State on 3 Dec 2026

- **WP0 done and approved** (commit `fdd2b6c`), with the review changes recorded as D-002. Contracts are frozen; changes need the owner's approval.
- **Decided**: Experiment A skeleton is one flat package (D-001); the cross-domain function share replaces the boundary-violation rate in A and is logged with `sql_function_count`, with a baseline line at step 0 (D-002). Protocol doc updated to match (RQ-A3, structural indicators, Table A1, debt-status rules, Ford et al., threats table) and re-exported to `docs/PROTOCOL.md`.
- **Task files** for WP2, WP3, WP4, WP5, WP7, WP8, WP9, WP10 in `tasks/`, plus `tasks/_common.md` and `tasks/launch.sh`. Workers not started yet.

## Server

- VM `team8-exp` (VMID 130 on the Proxmox/Ludus host hv1), Debian 13, x86_64, 16 vCPU, 32 GB RAM, 148 GB disk, LAN address 192.168.1.214 (DHCP). User `debian`, SSH key login only, passwordless sudo, member of `docker`.
- Installed: git, rsync, Docker (docker.io + docker-cli + buildx), uv (`~/.local/bin`). Claude Code and Codex: installed by the owner.
- `ANTHROPIC_API_KEY` lives in `~/.config/team8/anthropic.env` (mode 600), not exported in shells. Run anything that needs it through `scripts/with_key.sh <command>`, so Codex workers never inherit it. Pilot and test budget: $20 on the key. Use `--mock` until M2.
- Do not change anything on hv1 itself; it also runs other VMs and Ludus ranges.

## Next, in order

1. On the server: `uv sync`, `uv run pytest tests` (7 pass), check Docker, `codex --version`.
2. Start wave 1: `tasks/launch.sh WP3 WP7 WP8 WP9 WP10`, and WP2 with `SANDBOX=danger-full-access tasks/launch.sh WP2` (needs the Docker socket). Logs in `tasks/logs/`.
3. Yourself: WP1 (agent loop, `--mock` first), WP6 (prompts), then draft all 28 CR texts in `crs/` per `contracts/cr_schema.json` for the owner's approval (BUILD_PLAN 5.1 has the B calibration list).
4. WP4 when WP3 is merged; WP5 when the CR texts are approved.
5. Review each worker branch against its done-when test and the contracts before merging; reject edits outside the package's paths.
6. Use `--mock` for everything until M2 (real smoke run, 4 Dec 09:00). The API key is in `ANTHROPIC_API_KEY` on the server; only `harness/` reads it.

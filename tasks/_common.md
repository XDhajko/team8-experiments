## What this project is

A university software-engineering study (Team 8, course on software architecture). It measures how much effort an AI coding agent spends maintaining a small e-shop under different architecture practices (Lean, BDUF, Agile), and what architectural technical debt costs over a sequence of ordinary feature requests (categories, refunds, warehouses, accounting exports). Everything runs offline on our own toy code in local containers. "Debt items" are deliberate design shortcuts in our own code (direct database access across modules, an outdated self-written payment library, a hard-coded export script). The one "security check" is a unit test that detects whether the outdated self-written library `paylib` 1 is still in use; there is no real system, network target or exploit anywhere in this project.

## Rules for every worker (read before your task)

- Read `docs/PROTOCOL.md` and `docs/BUILD_PLAN.md` sections named in your task, and `prereg/decisions.md` in full. Decisions there override the build plan; the protocol overrides both. If something conflicts, stop and write it in `tasks/WPn_questions.md`.
- Contracts in `contracts/` are read-only. If one seems wrong, stop and write the problem in `tasks/WPn_questions.md`; do not work around it.
- You own only the paths listed in your task. Do not edit anything else, except adding pinned dependencies with `uv add` (test-only ones with `--dev`); the lead resolves lock-file conflicts at merge.
- Never copy anything from `hidden/` or from `crs/` into `codebases/`, and never make a path under `hidden/` or `crs/` reachable from an agent container.
- The API key is not in your environment and must never be: no task reads it, and no container the harness starts may receive it (the agent under test runs in Docker without it; only the host-side harness process calls the API).
- Python 3.12, standard library first. Fixed random seeds. No network in tests. No secrets in code; the API key is read only by `harness/` from `ANTHROPIC_API_KEY`, and no task here needs it.
- Run `uv run pytest <your test path>`; it must pass. Commit on your branch `wp<n>` in small commits.
- Finish with a short summary in `tasks/WPn_done.md`: what you built, how the done-when test proves it, anything left open.

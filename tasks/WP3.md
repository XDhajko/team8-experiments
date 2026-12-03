# Task WP3: Experiment A skeleton (flat)

Context: PROTOCOL "System under study", "Experiment A" (practice bundles, scenarios); `prereg/decisions.md` D-001 and D-002 (flat skeleton: this overrides BUILD_PLAN WP3's "/health only"); `docs/brief.md`. Contracts: `contracts/http_api.md`, `contracts/codebase_manifest.json` (`table_domains`, `conventions`).

You own: `codebases/a_skeleton/` only.

## Answers to your questions (lead, 3 Dec)

- The protocol's domain-package requirement applies to Experiment B only; the A skeleton is one flat package (D-001). The protocol text is updated (D-004).
- The 1,500–2,500 lines size applies to Experiment B; the A skeleton targets 400–700 lines (D-004).

Delete `tasks/WP3_questions.md` and continue.

## Build

- A FastAPI app that implements **every endpoint in `contracts/http_api.md`** exactly (status codes, error codes, field names, CSV format), in **one flat package**: `app/main.py` (routes with their SQL inline) and `app/db.py` (connection helper). No domain packages, no modules per business area, no service or repository layers. The starting code must be unstructured by design: boundaries are what the bundles decide later.
- Plain `sqlite3` with SQL strings, no ORM. Schema in `migrations/001_init.sql` with exactly the tables in `codebase_manifest.json` `table_domains`.
- `scripts/start.sh`, `scripts/stop.sh`, `scripts/migrate.py`, `scripts/seed.py` per the runtime conventions in `http_api.md`.
- Visible tests in `tests/` (the agent sees these): one happy-path test per endpoint, through HTTP against the running app.
- `docs/brief.md` and `docs/http_api.md`: copies of `docs/brief.md` and `contracts/http_api.md`. `README.md`: how to run and test, nothing about architecture.
- Pinned dependencies in `codebases/a_skeleton/pyproject.toml` + `uv.lock`, including every preinstalled package of D-003 (SQLAlchemy, psycopg[binary], PyMySQL, redis, PyYAML, fpdf2, reportlab, requests, Jinja2) even though the skeleton imports none of them. The README calls them only "packages installed in this environment" and never says what any is for.
- Size: aim for 400–700 lines of Python.

## Done when

`scripts/start.sh` serves `/health`; migrate and seed run; the visible tests pass; a contract test in `codebases/a_skeleton/tests/test_contract.py` exercises every endpoint and error code in `http_api.md`; `grep -rE "BDUF|Agile|Lean|domain-driven|hexagonal|layer" codebases/a_skeleton` finds nothing. Run: `cd codebases/a_skeleton && uv run pytest`.

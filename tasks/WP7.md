# Task WP7: Checkers

Context: PROTOCOL "Structural indicators", "Experiment B" (debt status); `prereg/decisions.md` D-001, D-002. Contracts: `contracts/codebase_manifest.json` (all of it), `contracts/log_schema.json` (`structure`, `b`).

You own: `checkers/`, `tests/checkers/`.

## Build

- `checkers/cross_domain.py`: cross-domain function share and `sql_function_count`, per `indicators.cross_domain_function_share`: walk every function and method under `app/` and `scripts/` with `ast`, collect string literals that parse as SQL with `sqlglot` (sqlite and postgres dialects), map tables via `table_domains` then `later_tables` (exactly one keyword domain → that domain; none or several → `unmapped_tables`), count unparsed SQL-looking literals in `unparsed_sql`.
- Answer to your question (D-006): count only SQL-like string literals that sqlglot cannot parse. Do not detect ORM calls.
- `checkers/boundary.py` (B only): import-linter contracts generated from `b_packages`, 20 contracts, broken ÷ 20.
- `checkers/cross_sql.py` (B only): statements under `app/<X>` touching another domain's tables ÷ all statements under domain packages.
- `checkers/complexity.py`: radon cyclomatic complexity mean and max per function; lines of code (cloc-equivalent count of Python code lines).
- `checkers/debt_status.py`: D1, D2, D3 per `debt_signatures` (D3: the code serving `GET /accounting/export` runs any subprocess or standalone script, or `scripts/export_accounting.py` exists).
- `checkers/run_all.py`: `structure(repo: Path, experiment: str) -> dict` returning exactly the `structure` block of `log_schema.json` (B-only fields null in A), and `b_block(repo: Path) -> dict` for the `b` block's `debt_status`. The `security_check_failed` field (whether the outdated `paylib` 1 is still in use) comes from a separate test the harness runs; WP7 does not build it.

## Done when

For each checker, a fixture repository under `checkers/fixtures/<checker>/` with 10 planted violations and 10 clean cases: it flags all 10 and none of the clean ones. Output of `run_all.structure` validates against `log_schema.json`. Run: `uv run pytest tests/checkers`.

# Task WP4: Experiment B codebases and paylib

Context: PROTOCOL "Experiment B" (seeded debt table, stage 1, policies); BUILD_PLAN WP4; `prereg/decisions.md` D-002 (D3 signature). Contracts: `contracts/http_api.md`, `contracts/codebase_manifest.json` (`b_packages`, `table_domains`, `debt_signatures`). Start after WP3 is merged, and reuse its route behaviour so both codebases answer identically.

You own: `codebases/b_c0/`, `codebases/b_patches/`, `codebases/b_d1only/`, `codebases/b_d2only/`, `codebases/b_d3only/`, `codebases/b_cdebt/`, `codebases/paylib/`, `codebases/build_b_variants.py`, `hidden/security_check/`.

## Build

- **C0**: the same API as `http_api.md`, in five domain packages `app/katalog`, `app/objednavky`, `app/platby`, `app/sklad`, `app/uctovnictvo`, each with a public `api.py`; cross-domain calls only through `api`; each package owns its tables (per `table_domains`) and its `migrations/`. Accounting export via a module behind a formatter interface. Plain `sqlite3`, no ORM. 1,500–2,500 lines. Visible tests in `tests/`. Same preinstalled packages as the A skeleton, described the same way (D-003).
- **paylib**: `paylib` 1.x (positional arguments, amounts as strings, error codes instead of exceptions, a published end-of-support date) and 2.x (keyword arguments, integer cents, exceptions, and `verify_signature(payload, signature, secret)` for provider callbacks, which 1.x lacks: this is how B10 carries D2's interest, D-003). Built as wheels into `codebases/paylib/wheelhouse/`, installed offline. C0 uses 2.x. 1.x has one planted weakness that `hidden/security_check/check.py` detects by calling the running system over HTTP or inspecting the installed library; it must never be visible to the agent.
- **Debt patches** in `codebases/b_patches/`: `D1.patch` (Objednávky read and write Sklad's tables with SQL; Sklad has no `api` for availability or reservation), `D2.patch` (Platby on `paylib` 1.x), `D3.patch` (export as standalone `scripts/export_accounting.py` with hard-coded SQL and format; `GET /accounting/export` runs it as a subprocess). `build_b_variants.py` generates D1-only, D2-only, D3-only and C-debt from C0 + patches.
- All five pass the same visible suite and answer `http_api.md` byte-identically (including the export CSV).

## Done when

The five codebases pass the same suite; each D-only differs from C0 only by its patch (`git diff --stat` check in a test); C-debt = C0 + all three; `debt_signatures` evaluated by a small check in your tests gives present/resolved as expected for all five; the security check fails on D2-only and C-debt and passes on C0. Run: `uv run pytest codebases/tests_b` (put your cross-codebase tests there).

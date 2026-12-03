# Pre-registration decisions

Protocol-relevant decisions made while building, in order. Each is part of the pre-registration commit of 4 December. Changes after that tag go to `amendments.md` instead.

## D-001 · 3 Dec 2026 · Experiment A skeleton is one flat package; a structure-agnostic indicator replaces the boundary-violation rate

**Decision.** The Experiment A skeleton runs the brief's core flows (products, stock, customers, orders, card payment, accounting entries and export, per `contracts/http_api.md`) in one flat `app/` package with no domain packages. The starting code is unstructured by design, so module boundaries are what the bundles decide.

**Why.** CRs 1–4 change existing orders and payments, and the hidden tests need endpoints to call, so the skeleton must already run the shop. Giving it five domain packages with public APIs would hand every bundle the module boundaries and APIs that Lean's phase 0 is supposed to decide, shrinking the difference Experiment A tests.

**Consequence for the indicators (clarifies RQ-A3, the structural indicators and Table A1).** In flat code, import contracts between domain packages do not exist, so the boundary-violation rate is undefined for any run that never creates the packages. In Experiment A it is replaced by:

- **Cross-domain function share** = functions that read or write tables of more than one domain ÷ functions that read or write at least one table.
  - Each table is mapped to its owning domain from the brief: products → Katalóg, stock → Sklad, customers and orders → Objednávky, payments → Platby, accounting entries, ledger and export → Účtovníctvo. The mapping, including the rule for tables created later, is frozen in `contracts/codebase_manifest.json`.
  - A function counts by the tables named in the SQL it contains directly. SQL the checker cannot parse (built dynamically) is counted and reported, not guessed.
  - Computed identically for every bundle at every snapshot, from the code alone, regardless of how it is organised.
  - Validated like the other checkers: 10 planted cross-domain functions and 10 clean ones; it must flag all 10 and none of the clean ones.

The protocol's *cross-module data access* indicator (statements touching another domain's tables, judged by the package a statement sits in) is also undefined in flat code. In Experiment A the cross-domain function share stands in for both (accepted 3 Dec, with the denominator and the later-table rule).

In Experiment B the codebases keep their five domain packages, because D1 is defined as the orders package reading Sklad's tables with no Sklad API. There the boundary-violation rate and cross-module data access are computed as the protocol states, and the cross-domain function share is reported as well.

**Where this changes the protocol's text.**
- RQ-A3: "boundary violations, cross-module data access" reads as "cross-domain function share" for Experiment A.
- Table A1: "boundary-violation rate at CR 10" reads as "cross-domain function share at CR 10".
- Essay 1's link to Ford, Parsons & Kua (2017): the cross-domain function share is the fitness function.
- Threats table: new row stating that the starting code is unstructured by design.

**Limitation (for the essay).** The indicator sees only SQL written directly in a function. Data access hidden behind a generic helper (for example `query(table_name)`) or an ORM is invisible to it, and such runs report a higher unparsed count.

## D-002 · 3 Dec 2026 · Contract review: baseline, denominator logged, D3 signature, brief

Changes made when WP0 was approved.

- **Baseline.** Every run's log starts with a baseline line (step 0, the starting code before any session) carrying the structure snapshot, including the cross-domain function share. It is reported as each run's baseline.
- **Denominator logged.** The structure block records `sql_function_count`, the number of functions naming at least one mapped table, beside the share.
- **D3 signature.** D3 is *present* if the code serving `GET /accounting/export` runs any standalone script or subprocess, or if `scripts/export_accounting.py` exists; *resolved* otherwise. The script-presence rule alone could be satisfied by renaming the script.
- **Brief.** "Card payments only" is no longer a rule that holds today. Paying by card stays in the brief as a description of how things work now, so CR 4 (card and bank transfer) is a genuine *extend*, not an overturn.

## D-003 · 3 Dec 2026 · Offline libraries, test clock, CR conventions

- **Preinstalled libraries.** Agent containers have no network (protocol), so every library a CR may need is installed in every codebase image from the start, identically for all groups, and listed in the codebase README as available: `psycopg[binary]` (CR 8, PostgreSQL), `PyYAML` (CR 8 mapping file), `fpdf2` (stable CR 7, invoice PDF), plus FastAPI, uvicorn, httpx and pytest. In Experiment B, `paylib` 1 and 2 are both in the offline wheelhouse. Nothing else can be installed during a run.
- **Test clock.** The two 15-minute reservation CRs (A10, B02) introduce `POST /test/advance-clock {"minutes": n}` in their interface block. The hidden tests use it instead of waiting. It is part of the CR's required behaviour, identical for every group.
- **Environment.** The evaluation sets `PAYMENT_CALLBACK_SECRET` (B10) and, from A08v on, `ACCOUNTING_DATABASE_URL`, with fixed values recorded in the harness.
- **Shared CR texts.** A10 and B02 (reservation) and A04 and B03 (bank transfer) use the same text and interface, so the two experiments ask for the same change where they overlap.
- **Track-dependent reference patches.** A10 follows different A tracks (volatile, stable), so its reference solution is stored per track as `A10.volatile.patch` and `A10.stable.patch` beside the `reference` base name.
- **Repayment CR texts** necessarily name the technical change (the protocol's repayment column describes them that way). The no-architecture rule applies to feature CRs only; `tests/test_crs.py` enforces it.

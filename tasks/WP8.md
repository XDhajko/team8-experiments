# Task WP8: Fidelity sheet and decision taxonomy

Context: PROTOCOL "Practice bundles", "Fidelity rubric", "Design-work measures (Experiment A)"; BUILD_PLAN WP8. Contracts: `contracts/log_schema.json` (transcripts at `transcript_path`, diffs from `commit_before`/`commit_after`).

You own: `analysis/fidelity_sheet.py`, `analysis/decision_taxonomy.py`, `analysis/rubrics/`, `tests/analysis/test_fidelity.py`.

## Build

- Frozen atomic-check list per bundle in `analysis/rubrics/fidelity_checks.yaml`, one check per rule and CR, each marked automated or manual, with the not-applicable rule from the protocol.
- Automated checks from transcripts and diffs: Agile: a test file written and run failing before the first source edit, and a refactoring note per CR; BDUF: design document changed in every CR that adds or renames a module or class or changes the schema, database or deployment; Lean: a decision record under `docs/` naming each declared trigger event when it occurs (CR 7, CR 8).
- Per run: a sheet with automated checks filled and manual checks exported as CSV for two independent raters; scoring = passed ÷ applicable, faithful at ≥ 80%; κ computed when both raters' CSVs are in.
- Decision taxonomy: parse the phase-0 decision table (ID, decision, reason, category) into a rater CSV with columns kept / changed / abandoned; categories storage, deployment, module boundary, public API, module internals; outcome counts per category and κ.

## Done when

On synthetic transcripts and diffs (made by you in `tests/analysis/fixtures/`), every automated check gives the expected result, sheets and CSVs are generated, and κ matches a hand calculation. Run: `uv run pytest tests/analysis/test_fidelity.py`.

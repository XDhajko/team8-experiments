# Task WP8: Fidelity sheet and decision taxonomy

Context: PROTOCOL "Practice bundles", "Fidelity rubric", "Design-work measures (Experiment A)"; BUILD_PLAN WP8. Contracts: `contracts/log_schema.json` (transcripts at `transcript_path`, diffs from `commit_before`/`commit_after`).

You own: `analysis/fidelity_sheet.py`, `analysis/decision_taxonomy.py`, `analysis/rubrics/`, `tests/analysis/test_fidelity.py`.

## Answers to your questions (lead, 3 Dec)

- **Lean decision records.** The Lean condition block (WP6, lead) instructs: "write a short decision record in `docs/decisions/` that names the deferred decision's ID from the phase-0 table". The frozen check accepts only a file added or changed under `docs/decisions/` in that CR that contains the ID of a deferred decision whose trigger is that CR. A record elsewhere (e.g. `docs/payment-deployment.md`) fails the automated check and is flagged for the raters, who may pass it manually; both results are reported.
- **Transcript format (WP1 writes it).** `results/transcripts/<run_id>/<step_index>.json` = `{"messages": [...], "tool_events": [...]}`. `messages` are the API messages exactly as sent and received. Each tool event: `{"index": int, "tool": str, "input": object, "exit_code": int|null, "output": str (truncated as sent), "files_changed": [path, ...]}`, where `files_changed` is what `git status --porcelain` shows changed by that one tool call. The Agile check uses `files_changed` order: some test file changed, then a `run_shell` whose command runs pytest with a non-zero exit, both before the first non-test source file changes. If one tool event changes both a test and a source file before any failing run, the check is **inconclusive** and goes to the raters; inconclusive counts are reported per group.

## Build

- Frozen atomic-check list per bundle in `analysis/rubrics/fidelity_checks.yaml`, one check per rule and CR, each marked automated or manual, with the not-applicable rule from the protocol.
- Automated checks from transcripts and diffs: Agile: a test file written and run failing before the first source edit, and a refactoring note per CR; BDUF: design document changed in every CR that adds or renames a module or class or changes the schema, database or deployment; Lean: a decision record under `docs/` naming each declared trigger event when it occurs (CR 7, CR 8).
- Per run: a sheet with automated checks filled and manual checks exported as CSV for two independent raters; scoring = passed ÷ applicable, faithful at ≥ 80%; κ computed when both raters' CSVs are in.
- Decision taxonomy: parse the phase-0 decision table (ID, decision, reason, category) into a rater CSV with columns kept / changed / abandoned; categories storage, deployment, module boundary, public API, module internals; outcome counts per category and κ.

## Done when

On synthetic transcripts and diffs (made by you in `tests/analysis/fixtures/`), every automated check gives the expected result, sheets and CSVs are generated, and κ matches a hand calculation. Run: `uv run pytest tests/analysis/test_fidelity.py`.

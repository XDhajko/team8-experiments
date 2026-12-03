# Experiment A rating instructions

Generate a fidelity sheet with `python -m analysis.fidelity_sheet generate results/<run_id>.jsonl <output> --repo <snapshot-repository> --root <transcript-root>`. The repository must contain both commits for each step. Transcript paths in the log resolve relative to the transcript root. Each output directory belongs to a single run.

Give each rater their own CSV and the underlying evidence. Raters fill every fidelity row independently with `pass`, `fail`, or, where the row allows it, `not_applicable`. Record the supporting commit, path, or transcript event and reasoning in `notes`. Use the protocol rubric for semantic judgments, including whether two successful test runs bracket a behaviour-preserving refactoring, whether an architecture change affects the design, and whether a Lean record actually settles the deferred decision. A rater can credit a trigger record outside `docs/decisions/` when the record provides that evidence.

The automated BDUF check recognizes Python module additions and renames, class additions and renames through AST comparison, and schema, database, and deployment changes through file and code markers. It identifies design documents by phase-0 filenames containing “design” or “architecture”, or by the sole phase-0 document when no filename matches. Unusual layouts and architecture changes expressed indirectly require rater judgment. The Lean check reads trigger IDs from phase-0 Markdown tables and recognizes CR labels or the volatile payment restart and accounting storage descriptions. Check the original trigger wording if the machine cannot classify it.

Use `python -m analysis.fidelity_sheet score <output> [--consensus <csv>]` after both raters have finished. Preserve the independent CSVs and put discussion outcomes in a separate consensus CSV with the same columns. The report retains independent and consensus human scores, alongside scores that use conclusive automated results and substitute the human rating for manual or inconclusive checks. A score excludes inapplicable rows. Cohen's κ uses the two independent ratings, with applicability as a rating category. Empty or degenerate comparisons yield JSON null. Use `python -m analysis.fidelity_sheet inconclusive <sheet.json> ...` for inconclusive counts by bundle.

# Decision taxonomy

Run `python -m analysis.decision_taxonomy <phase-0-document> <output>` for each BDUF or Lean run. A row is one decision on one subject. For modules, a module's list of classes is one internals decision. Use the phase-0 category and flag any coding-unit problem for discussion.

Compare each decision with the final code and documents. Mark exactly one outcome using `x`:

- **Kept** when the final system still follows the decision.
- **Changed** when the subject remains and the final system follows a revised version of the decision.
- **Abandoned** when the decision was dropped or superseded by a different approach, including when its subject was removed.

Add `--score` to report counts and Cohen's κ. Supply `--consensus <csv>` after resolving disagreements, preserving the original ratings. Compare BDUF and Lean only for module boundaries and public APIs. Report the other categories separately for BDUF.

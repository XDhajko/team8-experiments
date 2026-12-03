# WP8 complete

- Built the frozen Experiment A fidelity checklist, Git and transcript checks, per-run sheets, and independent rater CSVs. The scoring report includes applicability-adjusted scores, the 80% threshold, Cohen's κ, and review of automated results. Inconclusive checks can be counted by bundle.
- Built phase-0 decision extraction, independent outcome CSVs, and counts by decision category, with κ and optional consensus results.
- `uv run pytest tests/analysis/test_fidelity.py` passed all five tests. Synthetic transcripts and Git snapshots cover test-first ordering, refactoring evidence, design-update triggers, Lean trigger records, and applicability. CSV round trips reproduce hand-calculated κ values of 0.5 and 7/11.
- Architecture and trigger detection use file and text conventions documented in the rubric. Human consensus remains required for disagreements. No live run logs were used.

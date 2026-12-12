# Human ratings (Experiment A)

Two team members rated the Experiment A runs independently, by hand, from evidence files built from the agent transcripts. After both had submitted, they settled every disagreement together. This folder holds the independent ratings, the settled values (consensus) and the instructions the raters followed. These are the files the raters handed back, unchanged except that the raters are named by role (rater 1, rater 2).

| Folder | What was rated | Decision log |
|---|---|---|
| [pilot/round1/](pilot/round1/) | Fidelity of the six volatile pilot runs (gate 3). The two Agile runs failed the gate. | D-031 |
| [pilot/agile-repilot/](pilot/agile-repilot/) | Fidelity of the two Agile runs re-piloted with the amended Agile prompt. Gate 3 passed. | D-031 |
| [full/fidelity/](full/fidelity/) | Fidelity of all 36 full runs | D-029, D-032 |
| [full/decisions/](full/decisions/) | Fate of every phase-0 design decision in the 24 BDUF and Lean runs (kept / changed / abandoned), used for H-A3 | D-032 |

Each run folder holds `rater1.csv` and `rater2.csv`, the independent ratings, and `consensus.csv`, the agreed rating with a short reason in `notes`. The `DISAGREEMENTS*.md` files list the rows the raters settled together.

**Instructions given to the raters:** [pilot/RATER_GUIDE.md](pilot/RATER_GUIDE.md) for the pilot, and [full/RATING_GUIDE.md](full/RATING_GUIDE.md) for the full runs. The checks themselves are defined in [analysis/rubrics/](../analysis/rubrics/).

**Into the analysis.** Under D-029, `design_update` and `docs_only` were scored automatically in the full runs, so the raters saw those rows only in the six sample runs. [full/fidelity-scores.json](full/fidelity-scores.json) combines the automated checks with the consensus ratings into one score per run. [full/A-ratings.json](full/A-ratings.json) is the file the analysis reads:

```
uv run python -m analysis.analysis --ratings ratings/full/A-ratings.json --model model/out --out analysis/out
```

Agreement between the raters (D-032): fidelity 488 of 552 rows, κ 0.54; decisions κ 0.68.

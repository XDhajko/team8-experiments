# Experiment B Monte Carlo model

Run from the repository root with stage-1 JSONL paths and any available validation
JSONL paths. The loader identifies run types from their logged scenario and group.
It excludes pilot runs and requires complete stage-1 sequences.

```sh
uv run python -m model.simulate path/to/logs/*.jsonl
uv run pytest model/tests
```

The default destination is `model/out/`. The five CSVs supply the series and
90% predictive bands for Figure B1, the 24 grid rows for Figure B2, the
stage-1 estimates and 95% bootstrap intervals for Table B1, the release 1
and release 5 policy costs and incident counts for Table B2, and the five
release comparisons for each available validation policy in Table B3.
Validation error is (predicted − observed) / observed. The H-B5 verdict
uses release 5. With only P4 logs, the model can be refuted by P4 but
support requires both policies.

Run each sensitivity into a separate directory using `--out` together
with one of the following options.

- `--extend-principal` extends the linear interpolation beyond the measured
  touch count, with a floor of zero tokens.
- `--rule-of-three` uses min(1, 3/n) for items with zero observed events
  on the original D-only runs.
- `--multi-touch` independently draws a second touch category for each
  touching CR. If it names a different debt item, the model draws one of that
  item's calibrated templates for its excess. The original template sets
  base cost. At most one breakage is counted on that CR.
- `--arrangement clustered` groups sampled touch categories.
  `--arrangement dispersed` alternates them in rounds while categories
  have touches left. Both preserve the sampled category counts.
- `--budget-two` caps repayment attempts at two, including failed attempts.
- `--residual-adjusted` adds one fifth of the mean P0 validation gap
  (observed − predicted at release 5) to every release of every policy.
  This exploratory common additive term shifts costs by the same amount
  across policies. It requires P0 validation logs.

Repayment success pools the initial and late acceptance outcomes. Failed
attempts use their scheduled slot and wait for an unreserved slot. The
model counts the D2 security finding at the final feature position, which
is the post-support checkpoint in calibration, if D2 is still outstanding.
The validation predictions keep the model's retry rule. The measured
validation schedule has only the two preplanned P4 attempts, so any
simulated retry costs can contribute to the validation discrepancy.

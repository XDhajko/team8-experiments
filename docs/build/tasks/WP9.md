# Task WP9: Analysis notebook and power simulation

Context: PROTOCOL "Measurements", "Experiment A" (hypotheses, runs and outputs), "Experiment B" (hypotheses, outputs), "Statistics" (all), "Pilot and go/no-go gate" (criterion 5 projection); `prereg/decisions.md`. Contracts: `contracts/log_schema.json`, `contracts/run_matrix_schema.json`.

You own: `analysis/analysis.py`, `analysis/power_sim.py`, `analysis/synthetic.py`, `tests/analysis/test_analysis.py`.

## Answers to your questions (owner and lead, 3 Dec; D-005)

- **Horizon:** 5 releases of 2 CRs everywhere: simulation, H-B2, Table B2 (cum(5)) and validation (Table B3, H-B5) all use the same 10-CR, 5-release horizon.
- **Breakage:** functional. A CR breaks if after its last evaluation its own acceptance tests fail or any earlier CR's tests now fail, counted once at onset. Item rate = breaks per touching CR on the D-only codebase minus the C0 rate for the same templates, floored at 0; rule-of-three (3/n) stress case for zero events. Read it from `outcome.cr_passed` and `outcome.regressions` in the logs. Tokens are only cost.
- **Repaid state:** checked only in aggregate by the C-debt × P4 validation runs; otherwise an assumption. No stage-1 data for it.

## Build

- Read `results/*.jsonl` (validate each line against `log_schema.json`). Compute cum(K), L_r, S_r, G_r (Theil–Sen), delivered(K), collapsed runs, the baseline and CR 10 cross-domain function share.
- Family A and family B: two-sided exact Mann–Whitney U, Holm within family; medians, IQR, ratio of medians, Cliff's δ; 95% percentile bootstrap (10,000 resamples) of whole runs within group, reference medians recomputed inside each resample. The delivery rule: "cheaper" only if median delivered(K) is no more than 1 CR below the comparison group.
- Figures A1, B1, B2 and Tables A1, B1, B2, B3 as the protocol lists them, into `analysis/out/` (PNG + CSV). B1/B2/B3 read the model's output files (WP10); until WP10 is merged, use a stub reader with the same columns.
- `power_sim.py`: the pre-registered power simulation (exact test + Holm, log-normal costs, d = 1.5, 2, 3) and the pilot cost projection used by gate criterion 5.
- `synthetic.py`: synthetic logs with known effects.

## Done when

From synthetic logs with known effects, every pre-registered figure and table is produced, and the known effects are recovered (direction and Holm decisions as planted). The 5-vs-5 and 6-vs-6 exact p floors (2/252, 2/924) are asserted. Run: `uv run pytest tests/analysis/test_analysis.py`.

# Results summary for the essays (7 Dec 2026)

Tokens are context-inclusive tokens per run (M = million). Intervals are 95% bootstrap intervals unless marked otherwise. Ratios are medians, left ÷ right. Sources: `prereg/decisions.md` D-032 to D-036. Primary results are tagged `results-primary-2026-12-07` (bf4e612).

## 1. PRIMARY: Experiment A (pre-registered; 36 runs, n = 6 per cell)

All 36 runs delivered 10/10 CRs, with no collapses and no regressions. Three CRs failed, all A06s in the stable scenario (bduf-r2, lean-r3, lean-r6). 35/36 runs are faithful; the exception is A-volatile-agile-r1 at 76%. Inter-rater κ is 0.54 for fidelity and 0.68 for decisions.

Median cum(10), in M:

| | BDUF | Agile | Lean |
|---|---|---|---|
| Stable | 5.83 (5.03–6.74) | **4.04** (3.56–4.60) | 4.95 (4.34–6.05) |
| Volatile | 8.36 (7.82–10.02) | **6.49** (5.99–7.67) | 8.28 (7.03–8.84) |

Hypotheses:

- **H-A1 (volatile cum(10)): not supported.**
  - Lean/BDUF 0.99 (0.78–1.07), Cliff's δ −0.28, p 0.48, Holm 0.97.
  - Lean/Agile 1.28 (1.02–1.39), δ 0.78, p 0.026, Holm 0.10.
- **H-A2 (volatile late cost, CR 5–10): not supported.**
  - Lean/BDUF 1.02 (0.80–1.15), Holm 0.97.
  - Lean/Agile 1.20 (1.03–1.36), Holm 0.12.
- **H-A4 (stable, descriptive): pattern not met.**
  - Late cost: BDUF/Agile 1.40 (1.15–1.76), BDUF/Lean 1.04 (0.86–1.32).
  - Total: BDUF/Lean 1.18 (0.94–1.43).
- The verdicts are the same in the no-failed-CR and fidelity-compliant populations.
- **H-A3 (exploratory): abandoned share of module-boundary and public-API decisions.**

  | | BDUF | Lean |
  |---|---|---|
  | Stable | 8/84 (9.5%) | 11/69 (15.9%) |
  | Volatile | 6/110 (5.5%) | 0/68 (0%) |

## 2. PRIMARY: Experiment B (pre-registered; 54 runs, n = 6 per group)

- **H-B3: not supported.** No item's excess rejects 0 (all Holm-adjusted p ≥ 0.96).
  - Ratio of item-only to C0, touching-CR tokens:
    - D1 1.01 (0.90–1.34), p 0.70.
    - D2 0.95 (0.72–1.35), p 1.0.
    - D3 1.16 (0.87–1.62), p 0.24.
  - P(D1 > D2 > D3) = 0.07. D3 is inconclusive.
- **H-B5: inconclusive.** Release-5 prediction error:
  - P0 −3.5% (−17.8% to +10.2%).
  - P4 −13.0% (−22.2% to −0.7%).
  - The predicted sign of P4 − P0 is negative; the observed sign is positive.
- **Model:**
  - H-B1: Q-feature P4 lowest (probability best 0.60); Q-maint P0 lowest (0.80). Policies within 5% count as tied.
  - H-B2: pattern not met.
  - H-B4: 0/24 grid profiles have a distinguishable winner.
  - All registered sensitivities agree.
- Because H-B5 is inconclusive, stage-2 results are reported as worked examples, as the protocol requires.

## 3. EXTENSION: Experiment B (pre-registered D-035 after D-033; pooled n = 12; reported beside §2, never instead of it)

54 more runs (r7–r12) cost $7.67. One session hit the output cap; its CR passed.

H-B3 as an equivalence test (TOST, margin ±20%, 90% CI of the ratio):

| | n = 6 | n = 12 |
|---|---|---|
| D1 | 1.006 (0.912–1.291), not shown | **1.012 (0.918–1.102), equivalent** |
| D2 | 0.953 (0.753–1.278), not shown | 1.028 (0.916–1.269), not shown |
| D3 | 1.158 (0.928–1.558), not shown | 1.042 (0.880–1.236), not shown |

- **Registered superiority test, n = 12:** no rejection (Holm p 1.0 for all items). P(D1 > D2 > D3) = 0.14.
- **H-B5 at n = 12: supported.**
  - P0 −3.3% (−12.1% to +5.6%).
  - P4 −7.5% (−14.8% to +1.1%).
  - The sign of P4 − P0 is still mispredicted (predicted negative, observed positive).
- **Model at n = 12:**
  - P0 is lowest in both profiles: Q-feature 0.575, with P1–P4 tied; Q-maint 0.755, with P4 tied.
  - H-B2: pattern not met. H-B4: 0/24.
  - All sensitivities keep P0 lowest and H-B5 supported. Clustered and dispersed arrangements each give one P0 winner (grid-10-05).

## 4. EXPLORATORY (D-034; post hoc, not pre-registered; hypothesis-generating only)

**A: input attributable to reading `docs/`.** Each read is costed as estimated result tokens × the requests it stays in context. Calibration: 0.40 tokens per character, r² 0.994. Median per run:

| | Reads | Attributed input | Share of input |
|---|---|---|---|
| Stable Agile | 11.5 | 0.18 M | 4.4% |
| Stable BDUF | 38.5 | 1.51 M | 29.7% |
| Stable Lean | 20 | 0.74 M | 14.9% |
| Volatile Agile | 8.5 | 0.11 M | 1.6% |
| Volatile BDUF | 44 | 1.65 M | 20.7% |
| Volatile Lean | 21 | 0.64 M | 7.6% |

Share of the cum(10) gap to Agile explained by the docs overhead:

| | Lean | BDUF |
|---|---|---|
| Stable | 0.62 (0.28–2.61) | 0.75 (0.46–1.44) |
| Volatile | 0.30 (0.17–0.99) | 0.82 (0.53–2.14) |

Only `read_file` calls are counted.

**B: D-024 agent-created / agent-repaid debt outside repayment CRs.** Only D1 ever changes; D2 and D3 are 0/0 everywhere.

| | n = 6 | n = 12 |
|---|---|---|
| C0 | 4/3 | 9/7 |
| D1-only | 0/5 | 1/9 |
| D2-only | 3/2 | 8/5 |
| D3-only | 5/2 | 7/3 |
| C-debt P0 | 2/4 | 2/8 |
| C-debt P4 | 3/3 | 4/3 |

## Files

- **Primary figures and tables:** `analysis/out/essay/`. Figures A1, B1 and B2 are 300 dpi PNG and SVG; Tables A1, B1, B2 and B3 are CSV. All other primary outputs are in `analysis/out/`, `model/out/` and `model/out-sens-*/`.
- **Extension:** `analysis/out-ext/essay/` (same set, B pooled), `analysis/out-ext/h_b3_tost.csv`, `analysis/out-ext/h_b3_tost_n6.csv`, `model/out-ext/` and `model/out-ext-sens-*/`.
- **Exploratory:** `analysis/out-exploratory/d034/`, and the pooled debt counts in `analysis/out-ext/debt_transitions.csv`.

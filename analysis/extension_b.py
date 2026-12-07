"""D-035: Experiment B extension, H-B3 as an equivalence test (TOST).

For each debt item, the H-B3 measure (summed tokens of the item's touching CRs) is compared between the
item-only calibration group and C0 as a ratio of medians. Its 90% percentile bootstrap interval (same
bootstrap as the primary analysis: seed 901, 10,000 draws) decides: equivalent within ±20% if the whole
interval lies in [0.80, 1.20], which is TOST at alpha 0.05 per side. Otherwise equivalence is not shown.
`--reps` restricts to the given repetitions (1-6 = the primary n = 6 runs).
"""
import argparse
from pathlib import Path
from statistics import median

import numpy as np

from analysis.analysis import (ITEMS, Bootstrap, features_matching, groups_for, load_runs, ratio, tokens,
                               touch_templates, write_csv)

MARGIN = 0.20


def verdict(low, high, margin=MARGIN):
    return "equivalent" if 1 - margin <= low and high <= 1 + margin else "equivalence_not_shown"


def tost(runs, margin=MARGIN):
    groups = groups_for(runs, "B", "calibration", ("c0", "d1only", "d2only", "d3only"), lambda run: True)
    boot, templates, rows = Bootstrap(groups), touch_templates(), []
    for item in ITEMS:
        group = item.lower() + "only"
        cost = lambda run, touching=templates[item]: sum(map(tokens, features_matching(run, touching)))
        debt, base = boot.values(group, cost), boot.values("c0", cost)
        draws = ratio(np.median(boot.sample(group, cost), axis=1), np.median(boot.sample("c0", cost), axis=1))
        low, high = np.percentile(draws[np.isfinite(draws)], [5, 95])
        rows.append({"item": item, "n_debt": len(debt), "n_c0": len(base),
                     "debt_median": median(debt), "c0_median": median(base),
                     "ratio": float(ratio(median(debt), median(base))), "ratio_lo90": low, "ratio_hi90": high,
                     "margin": margin, "verdict": verdict(low, high, margin),
                     "excludes_1": bool(low > 1 or high < 1)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reps", type=int, nargs="*")
    args = parser.parse_args()
    runs = [run for run in load_runs(args.results)
            if not args.reps or run.identity["rep"] in args.reps]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.out, tost(runs))


if __name__ == "__main__":
    main()

import csv
import json
from math import comb

import numpy as np

from model.params import from_logs
from model.report import run
from model.simulate import Settings, make_histories, profiles, simulate, stack_estimates

TAGS = (0, 1, 2, 3, 1, 2, 0, 1, 3, 2)
CRS = tuple(f"B{i:02}" for i in range(1, 11))
BASE = np.arange(1700, 2700, 100)
EXCESS = (0, 600, 850, 350)
INITIAL = (0, 700, 1200, 350)
LATE = (0, 1600, 1900, 650)
POLICIES = {
    "P0": (), "P1": ((1, 2), (2, 1), (3, 3)), "P2": ((1, 1), (2, 3), (3, 2)),
    "P3": ((1, 3), (2, 1), (3, 2)), "P4": ((1, 1), (3, 2)),
}


def synthetic_logs(path, repetitions=200):
    rng = np.random.default_rng(410)
    with path.open("w") as log:
        def write(group, scenario, rep, steps):
            for index, (cr, tokens, passed, regressions) in enumerate(steps, 1):
                row = {
                    "identity": {
                        "run_id": f"B-{scenario}-{group}-r{rep}",
                        "experiment": "B", "group": group, "scenario": scenario,
                        "step_index": index, "cr_id": cr,
                        "step_kind": "repayment" if cr.startswith("R-") else "feature",
                    },
                    "usage": {"total_tokens": int(tokens)},
                    "outcome": {"cr_passed": bool(passed), "regressions": int(regressions)},
                }
                log.write(json.dumps(row) + "\n")

        for rep in range(1, repetitions + 1):
            for item in range(4):
                group = f"d{item}only" if item else "c0"
                steps = []
                for i, (cr, tag) in enumerate(zip(CRS, TAGS)):
                    tokens = BASE[i] + (EXCESS[item] if item == tag else 0)
                    failed = rng.random() < 0.05
                    regression = item == tag == 1 and rng.random() < 0.2
                    steps.append((cr, tokens + rng.integers(-100, 101), not failed, regression))
                if item:
                    repay = f"R-D{item}"
                    steps.append((repay, LATE[item] + rng.integers(-100, 101), True, 0))
                    write(group, "initial_principal", rep,
                          [(repay, INITIAL[item] + rng.integers(-100, 101), True, 0)])
                write(group, "calibration", rep, steps)

        for policy in ("P0", "P4"):
            steps = []
            for release in range(1, 6):
                for due, item in POLICIES[policy]:
                    if release == due:
                        touches = TAGS[:2 * (release - 1)].count(item)
                        principal = INITIAL[item] + (LATE[item] - INITIAL[item]) * touches / TAGS.count(item)
                        steps.append((f"R-D{item}", principal, True, 0))
                for i in range(2 * (release - 1), 2 * release):
                    repaid = any(due <= release and item == TAGS[i] for due, item in POLICIES[policy])
                    steps.append((CRS[i], BASE[i] + (0 if repaid else EXCESS[TAGS[i]]), True, 0))
            write(f"cdebt_{policy.lower()}", "validation", 1, steps)
    return path


def expected_cost(shares, schedule):
    # Independent expectation for iid touches and certain repayment.
    base = sum(q * BASE[np.array(TAGS) == tag].mean() for tag, q in enumerate(shares))
    paid = set()
    release_costs = []
    for release in range(1, 6):
        cost = 2 * base
        for due, item in schedule:
            if due != release:
                continue
            n = 2 * (release - 1)
            q = shares[item]
            capped_touches = sum(min(k, TAGS.count(item)) * comb(n, k) * q**k * (1-q)**(n-k)
                                 for k in range(n + 1))
            cost += INITIAL[item] + (LATE[item] - INITIAL[item]) * capped_touches / TAGS.count(item)
            paid.add(item)
        cost += sum(2 * shares[item] * EXCESS[item] for item in (1, 2, 3) if item not in paid)
        release_costs.append(cost)
    return np.cumsum(release_costs)


def test_recover_policy_costs_from_200_runs_per_group(tmp_path):
    params = from_logs([synthetic_logs(tmp_path / "synthetic.jsonl")])
    assert len(params.clean) == 200
    assert [len(group) for group in (*params.debt, *params.early)] == [200] * 6
    point = params.estimate()
    np.testing.assert_allclose(point.base, BASE, atol=15)
    np.testing.assert_allclose(point.breakage[0], .19, atol=.07)
    np.testing.assert_array_equal(point.success, [1, 1, 1])
    rng = np.random.default_rng(929)
    estimates = stack_estimates([params.estimate(rng) for _ in range(2000)])
    for name in ("Q-feature", "Q-maint"):
        shares = profiles()[name]
        histories = make_histories(rng, (2000, 50), shares)
        for policy, schedule in POLICIES.items():
            expected = expected_cost(shares, schedule)
            actual = simulate(estimates, histories, policy).cumulative.mean(axis=(0, 1))
            assert np.all(np.abs(actual - expected) <= np.maximum(500, .1 * expected))


def test_csv_pipeline_and_sensitivities(tmp_path):
    log = synthetic_logs(tmp_path / "synthetic.jsonl", repetitions=5)
    out = tmp_path / "out"
    run([log], out, draws=15, histories_per_draw=9,
        settings=Settings(rule_of_three=True, multi_touch=True, arrangement="dispersed", budget=2),
        residual_adjusted=True)
    expected_rows = {"figure_b1": 50, "figure_b2": 24, "table_b1": 10,
                     "table_b2": 130, "table_b3": 10}
    for name, count in expected_rows.items():
        with (out / f"{name}.csv").open() as source:
            rows = list(csv.DictReader(source))
        assert len(rows) == count
    with (out / "table_b3.csv").open() as source:
        assert {row["h_b5"] for row in csv.DictReader(source)} == {"supported"}

from pathlib import Path
import sys

import csv

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from analysis.analysis import (
    analyze, cheaper, exact_u, holm, load_runs, read_run, sustained_crossing, verdict,
)
from analysis.power_sim import lognormal_ratio, project_cost, simulate_power
from analysis.synthetic import run_rows, synthetic_logs, synthetic_model, write_run


def csv_rows(directory, name, **criteria):
    with (directory / f"{name}.csv").open(newline="", encoding="utf-8") as file:
        return [row for row in csv.DictReader(file)
                if all(row[key] == value for key, value in criteria.items())]


@pytest.mark.parametrize(("n", "denominator"), [(5, 252), (6, 924)])
def test_exact_p_floor(n, denominator):
    assert exact_u(range(n), range(n, 2 * n)) == (0, 2 / denominator)
    assert exact_u(range(n, 2 * n), range(n)) == (n**2, 2 / denominator)


def test_ties_and_holm():
    assert exact_u([1, 1, 1], [1, 1, 1]) == (4.5, 1)
    assert exact_u([0, 0, 1], [1, 2, 2]) == (.5, .2)
    assert np.allclose(holm([.03, .002, .004, .60]), [.06, .008, .012, .60])
    assert cheaper(8, 10, 7, 9) == "cost_delivery_tradeoff"
    assert cheaper(8, 10, 8, 9) == "cheaper"
    assert sustained_crossing([5, 3, 5, 3], [4, 4, 4, 4]) == 3
    assert sustained_crossing([5, 3, 5], [4, 4, 4]) is None
    assert verdict([(-.15, .15), (-.01, .01)]) == "supported"
    assert verdict([(-.16, -.09), (-.01, .01)]) == "inconclusive"
    assert verdict([(-.21, -.16), (-.01, .01)]) == "refuted"


def test_invalid_log_reports_file_and_line(tmp_path):
    rows = list(run_rows("A", "stable", "lean", 1, [("A01", 100, True, 0)]))
    rows[1]["outcome"]["regressions"] = -1
    path = write_run(tmp_path, rows)
    with pytest.raises(ValueError, match=r"jsonl:2: -1"):
        read_run(path)


def test_reports_recover_planted_effects(tmp_path):
    results, model, out = (tmp_path / name for name in ("results", "model", "out"))
    ratings = synthetic_logs(results)
    synthetic_model(model)
    write_run(results, run_rows("A", "volatile", "lean", 1, [("A01", 100, True, 0)], pilot=True))
    assert len(load_runs(results)) == 90
    analyze(results, model, out, ratings=ratings)

    for name in ("figure_a1", "figure_b1", "figure_b2"):
        assert (out / f"{name}.png").read_bytes().startswith(b"\x89PNG")
        assert csv_rows(out, name)
    for name in ("table_a1", "table_b1", "table_b2", "table_b3"):
        assert csv_rows(out, name)

    volatile = csv_rows(out, "contrasts_a", population="primary", scenario="volatile")
    assert len(volatile) == 4
    for row in volatile:
        assert row["reject"] == row["favours_lean"] == "True"
        assert float(row["median_ratio_hi"]) < 1
        assert float(row["cliffs_delta"]) == -1
        assert float(row["p_holm"]) == 4 * (2 / 924)
    stable = csv_rows(out, "contrasts_a", population="primary", scenario="stable")
    assert len(stable) == 3
    assert all(row["p"] == "" and float(row["median_ratio"]) < 1 for row in stable)

    b = {row["contrast"]: row for row in csv_rows(out, "contrasts_b", population="primary")}
    assert [b[f"H-B3_D{i}"]["positive_excess"] for i in range(1, 4)] == ["True", "True", "False"]
    assert float(b["H-B3_D3"]["p"]) == 1
    assert b["validation_P4_vs_P0"]["reject"] == "True"
    assert float(b["validation_P4_vs_P0"]["median_ratio"]) < 1
    a1, = csv_rows(out, "table_a1", population="primary", scenario="volatile", bundle="lean")
    assert float(a1["baseline_share"]) == .4
    assert float(a1["cr10_share"]) == .2
    assert float(a1["growth"]) == 2
    assert float(a1["late"]) == 711
    assert a1["fidelity_compliant"] == "5"
    assert a1["public API_abandoned"] == "0"
    agile, = csv_rows(out, "table_a1", population="primary", scenario="volatile", bundle="agile")
    assert agile["collapsed_runs"] == "1"
    secondary, = csv_rows(out, "table_a1", population="no_failed_cr", scenario="volatile", bundle="agile")
    assert secondary["runs"] == "5"
    ag0, = csv_rows(out, "figure_a1", scenario="volatile", bundle="agile", cr="0")
    assert float(ag0["percent"]) == 0
    d1, = csv_rows(out, "table_b1", item="D1", template="B02")
    assert float(d1["principal_ratio"]) == 2
    assert float(d1["excess"]) == 80
    assert int(d1["template_breaks"]) == 1
    assert float(d1["breakage_rate"]) == 1 / 18
    d3, = csv_rows(out, "table_b1", item="D3", template="B04")
    assert float(d3["breakage_stress_rate"]) == 3 / 12
    assert float(d3["relative_excess_lo"]) >= -.05
    assert float(d3["relative_excess_hi"]) <= .05
    assert len(csv_rows(out, "table_b2")) == 26 * 5
    validation = csv_rows(out, "table_b3")
    assert {(row["policy"], row["release"], row["h_b5"]) for row in validation} == {
        ("P0", "5", "supported"), ("P4", "5", "supported")}
    assert all(row["observed_p4_minus_p0_sign"] == "-1" for row in validation)
    p4, = csv_rows(out, "runs", run_id="B-validation-cdebt_p4-r1")
    assert float(p4["cum2"]) == 262
    assert float(p4["cum10"]) == 1220
    points = csv_rows(out, "figure_a1", scenario="volatile", bundle="lean", cr="10")
    assert float(points[0]["lo"]) < float(points[0]["percent"]) < float(points[0]["hi"])


def test_power_and_pilot_projection(tmp_path):
    result = simulate_power(trials=120, seed=10)
    assert result == simulate_power(trials=120, seed=10)
    assert [r["d"] for r in result] == [1.5, 2, 3]
    assert result[0]["h_a1_power"] < result[2]["h_a1_power"]
    for row in result:
        multiplier = lognormal_ratio(row["d"], row["log_sigma"])
        cv = np.sqrt(np.expm1(row["log_sigma"] ** 2))
        assert (multiplier - 1) / (cv * np.sqrt((multiplier**2 + 1) / 2)) == pytest.approx(row["d"])
    for rep in (1, 2):
        schedule = [("B01", 100_000, True, 0), ("B02", 100_000, False, 0)]
        write_run(tmp_path, run_rows("B", "calibration", "c0", rep, schedule, pilot=True))
    runs = load_runs(tmp_path, pilot=True)
    report = project_cost(runs, 792, sustained_429=False, elapsed_hours=.1)
    assert report["pilot_sessions"] == 4
    assert report["projected_usd"] == pytest.approx(79.2)
    assert report["projected_hours"] == pytest.approx(19.8)
    assert report["gate_5_pass"]
    for planned, throttled, hours in ((801, False, .1), (792, True, .1), (792, False, .2)):
        assert not project_cost(runs, planned, sustained_429=throttled, elapsed_hours=hours)["gate_5_pass"]


def test_cap_gate_per_group():
    from types import SimpleNamespace as NS
    from analysis.power_sim import cap_gate

    def run(group, stops):
        return NS(identity={"group": group}, sessions=[{"outcome": None}] + [{"outcome": {"stop_reason": s}} for s in stops])
    ok = cap_gate([run("lean", ["done"] * 10), run("bduf", ["done"] * 9 + ["token_cap"])])
    assert ok["gate_caps_pass"] and ok["cap_share_by_group"]["bduf"] == 0.1
    assert not cap_gate([run("agile", ["done"] * 8 + ["cost_cap", "tool_cap"])])["gate_caps_pass"]


def test_d024_debt_present_population_and_transitions(tmp_path):
    import json

    results, out = tmp_path / "results", tmp_path / "out"
    synthetic_logs(results)

    def set_d1(run_id, from_step, status):
        path = results / f"{run_id}.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows[from_step:]:
            row["b"]["debt_status"]["D1"] = status
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    set_d1("B-calibration-d1only-r1", 5, "resolved")  # agent repays D1 in feature CR B05
    set_d1("B-calibration-c0-r1", 2, "present")  # agent creates D1 in B02
    analyze(results, tmp_path / "no-model", out)

    primary = {row["template"]: row for row in csv_rows(out, "table_b1", item="D1")}
    secondary = {row["template"]: row for row in csv_rows(out, "table_b1_debt_present", item="D1")}
    assert "population" not in primary["B08"] and primary["B08"]["touching_crs"] == "18"  # ITT keeps all
    assert [secondary[t]["debt_crs_kept"] for t in ("B02", "B05", "B08")] == ["6", "6", "5"]
    assert secondary["B08"]["touching_crs"] == "17" and secondary["B08"]["touching_c0_crs"] == "18"
    assert float(secondary["B08"]["breakage_rate"]) == pytest.approx(1 / 17)
    assert float(secondary["B08"]["post_repayment_success"]) == 1  # r1's R-D1 is excluded, not failed
    # Where every CR had its item, the secondary estimates equal the primary ones.
    for p_row, s_row in zip(csv_rows(out, "table_b1", item="D2"), csv_rows(out, "table_b1_debt_present", item="D2")):
        assert {k: s_row[k] for k in p_row} == p_row

    transitions = {(r["group"], r["item"]): r for r in csv_rows(out, "debt_transitions", scenario="calibration")}
    assert (transitions["d1only", "D1"]["agent_repaid"], transitions["d1only", "D1"]["agent_created"]) == ("1", "0")
    assert (transitions["c0", "D1"]["agent_created"], transitions["c0", "D1"]["agent_repaid"]) == ("1", "0")
    assert transitions["d2only", "D2"]["agent_repaid"] == "0"
    assert not any(r["experiment"] == "A" for r in transitions.values())


def test_debt_present_display_marks_nan_only():
    from analysis.analysis import NO_ELIGIBLE, show_no_eligible
    rows = show_no_eligible([{"item": "D1", "excess": float("nan"), "c0": 1.5, "kept": 0, "note": ""}])
    assert rows == [{"item": "D1", "excess": NO_ELIGIBLE, "c0": 1.5, "kept": 0, "note": ""}]


def test_d035_tost_verdict():
    from analysis.extension_b import verdict
    assert verdict(0.85, 1.15) == "equivalent"
    assert verdict(0.79, 1.10) == "equivalence_not_shown"
    assert verdict(0.90, 1.21) == "equivalence_not_shown"

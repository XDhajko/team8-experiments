"""Generate the frozen run matrices (pilot, Experiment A, Experiment B) from the protocol's design.

Rows are ordered repetition-major (rep 1 of every group, then rep 2, ...) so no group runs entirely early or late.
Seeds are derived from the run_id. Rerunning this script must reproduce the committed YAML byte for byte.
"""
import hashlib
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
A_PHASE0 = {"bduf": "phase0_bduf", "agile": None, "lean": "phase0_lean"}
B_CRS = [f"B{i:02d}" for i in range(1, 11)]
P4 = ["R-D1", "B01", "B02", "B03", "B04", "R-D2", *B_CRS[4:]]  # R-D1 before release 1, R-D2 before release 3


def a_steps(scenario):
    t = scenario[0]  # v | s
    return ["A01", "A02", "A03", "A04", *[f"A0{i}{t}" for i in range(5, 10)], "A10"]


def row(prefix, exp, scenario, group, rep, codebase, steps, condition=None, phase0=None):
    run_id = f"{prefix}{exp}-{scenario}-{group}-r{rep}"
    return {"run_id": run_id, "experiment": exp, "group": group, "scenario": scenario, "rep": rep,
            "codebase": codebase, "condition": condition, "phase0": phase0, "steps": steps,
            "seed": int(hashlib.sha256(run_id.encode()).hexdigest()[:8], 16)}


def a_rows(reps, scenarios, prefix=""):
    return [row(prefix, "A", sc, g, r, "a_skeleton", a_steps(sc), condition=g, phase0=A_PHASE0[g])
            for r in reps for sc in scenarios for g in A_PHASE0]


def b_stage1(reps, prefix=""):
    out = []
    for r in reps:
        out.append(row(prefix, "B", "calibration", "c0", r, "b_c0", B_CRS))
        for i in (1, 2, 3):
            out.append(row(prefix, "B", "calibration", f"d{i}only", r, f"b_d{i}only", [*B_CRS, f"R-D{i}"]))
        for i in (1, 2, 3):
            out.append(row(prefix, "B", "initial_principal", f"d{i}only", r, f"b_d{i}only", [f"R-D{i}"]))
    return out


def b_validation(reps, policies, prefix=""):
    steps = {"cdebt_p0": B_CRS, "cdebt_p4": P4}
    return [row(prefix, "B", "validation", p, r, "b_cdebt", steps[p]) for r in reps for p in policies]


MATRICES = {
    "pilot.yaml": a_rows([1, 2], ["volatile"], "pilot-") + b_stage1([1], "pilot-") + b_validation([1], ["cdebt_p4"], "pilot-"),
    "exp_a.yaml": a_rows(range(1, 7), ["volatile", "stable"]),
    "exp_b.yaml": b_stage1(range(1, 7)) + b_validation(range(1, 7), ["cdebt_p0", "cdebt_p4"]),
    # D-035 pre-registered extension: reps 7-12 of the same frozen design; new run_ids give new seeds
    "exp_b_ext.yaml": b_stage1(range(7, 13)) + b_validation(range(7, 13), ["cdebt_p0", "cdebt_p4"]),
    # M2 smoke run: one real run of 2 CRs; rep 6 keeps its id apart from the pilot's r1/r2; pilot- keeps it out of analysis
    # D-013 development runs before the freeze: excluded from all analysis, results under dev/;
    # r2 reruns them after D-014 to D-016; r3 reruns A after D-017, r4 after D-018 and D-019
    "dev.yaml": [r for r in a_rows([1, 2, 3, 4], ["volatile"], "dev-") if r["group"] == "bduf"]
                + b_validation([1, 2], ["cdebt_p4"], "dev-"),
    "smoke.yaml": [row("pilot-", "A", "volatile", "agile", 6, "a_skeleton", ["A01", "A02"], condition="agile")],
}

if __name__ == "__main__":
    for name, rows in MATRICES.items():
        (HERE / name).write_text(yaml.safe_dump(rows, sort_keys=False, default_flow_style=None, width=200))
        sessions = sum(len(r["steps"]) + bool(r["phase0"]) for r in rows)
        print(f"{name}: {len(rows)} runs, {sessions} sessions")

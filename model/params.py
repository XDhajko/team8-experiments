"""Fit Experiment B parameters by resampling complete stage-1 runs."""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

ITEMS = ("D1", "D2", "D3")
TEMPLATES = tuple(f"B{i:02}" for i in range(1, 11))
# 0 is an untouched template. 1–3 correspond to D1–D3.
TOUCH = np.array([0, 1, 2, 3, 1, 2, 0, 1, 3, 2])
CALIBRATED = np.bincount(TOUCH)[1:]


@dataclass(frozen=True)
class Estimate:
    base: np.ndarray
    excess: np.ndarray
    initial: np.ndarray
    late: np.ndarray
    success: np.ndarray
    breakage: np.ndarray
    events: np.ndarray
    clean_events: np.ndarray
    opportunities: np.ndarray
    clean_opportunities: np.ndarray

    @property
    def principal_ratio(self):
        return np.divide(
            self.late, self.initial, out=np.full_like(self.late, np.nan, dtype=float),
            where=self.initial != 0,
        )


@dataclass(frozen=True)
class Params:
    clean: np.ndarray
    debt: tuple[np.ndarray, ...]
    early: tuple[np.ndarray, ...]

    def estimate(self, rng=None) -> Estimate:
        def resample(runs):
            if rng is None:
                return runs
            return runs[rng.integers(len(runs), size=len(runs))]

        clean = resample(self.clean)
        base = clean[:, :, 0].mean(axis=0)
        excess = np.zeros(len(TEMPLATES))
        initial, late, success = [], [], []
        events, clean_events, opportunities, clean_opportunities = [], [], [], []
        for item, (runs, early_runs) in enumerate(zip(self.debt, self.early), 1):
            debt = resample(runs)
            early = resample(early_runs)
            touch = TOUCH == item
            excess[touch] = debt[:, :10, 0][:, touch].mean(axis=0) - base[touch]
            initial.append(early[:, 0].mean())
            late.append(debt[:, -1, 0].mean())
            # Both initial and post-calibration attempts measure acceptance.
            success.append(np.concatenate((early[:, 1], debt[:, -1, 1])).mean())
            events.append(debt[:, :10, 1][:, touch].sum())
            clean_events.append(clean[:, :, 1][:, touch].sum())
            opportunities.append(len(debt) * touch.sum())
            clean_opportunities.append(len(clean) * touch.sum())
        breakage = np.maximum(
            0, np.divide(events, opportunities) - np.divide(clean_events, clean_opportunities)
        )
        return Estimate(
            base, excess, *map(np.asarray, (initial, late, success, breakage, events,
                                           clean_events, opportunities, clean_opportunities))
        )


def _read_runs(paths, scenarios):
    runs = {}
    seen = set()
    for path in paths:
        with Path(path).open(encoding="utf-8") as source:
            for line in source:
                if not line.strip():
                    continue
                row = json.loads(line)
                identity = row["identity"]
                if (identity["experiment"] != "B" or identity["scenario"] not in scenarios
                        or identity["run_id"].startswith("pilot-")
                        or identity["step_kind"] == "baseline"):
                    continue
                run_id = identity["run_id"]
                step = identity["step_index"]
                if (run_id, step) in seen:
                    raise ValueError(f"{run_id}: duplicate step {step}")
                seen.add((run_id, step))
                runs.setdefault(run_id, []).append(row)
    for run_id, rows in sorted(runs.items()):
        rows.sort(key=lambda row: row["identity"]["step_index"])
        identity = rows[0]["identity"]
        if any((row["identity"]["group"], row["identity"]["scenario"],
                row["identity"]["step_index"]) != (identity["group"], identity["scenario"], step)
               for step, row in enumerate(rows, 1)):
            raise ValueError(f"{run_id}: inconsistent run or missing step")
        yield identity, rows


def _check_steps(identity, rows, expected):
    actual = [(row["identity"]["cr_id"], row["identity"]["step_kind"]) for row in rows]
    if actual != [(cr, "repayment" if cr.startswith("R-") else "feature") for cr in expected]:
        raise ValueError(f"{identity['run_id']}: expected complete sequence {expected}")


def from_logs(paths) -> Params:
    """Load complete calibration and standalone repayment runs from JSONL paths."""
    clean, debt, early = [], [[], [], []], [[], [], []]
    groups = {f"{item.lower()}only": index for index, item in enumerate(ITEMS)}
    for identity, rows in _read_runs(paths, {"calibration", "initial_principal"}):
        group = identity["group"]
        standalone = identity["scenario"] == "initial_principal"
        if group == "c0" and not standalone:
            expected, destination = TEMPLATES, clean
        elif group in groups:
            index = groups[group]
            repayment = ("R-" + ITEMS[index],)
            expected = repayment if standalone else TEMPLATES + repayment
            destination = early[index] if standalone else debt[index]
        else:
            raise ValueError(f"{identity['run_id']}: unexpected stage-1 group {group}")
        _check_steps(identity, rows, expected)
        values = []
        for row in rows:
            outcome = row["outcome"]
            passed = outcome["cr_passed"]
            if not isinstance(passed, bool):
                raise ValueError(f"{identity['run_id']}: missing CR evaluation outcome")
            repayment = row["identity"]["step_kind"] == "repayment"
            event = passed if repayment else not passed or outcome["regressions"] > 0
            values.append((row["usage"]["total_tokens"], int(event)))
        destination.append(values[0] if standalone else values)
    if not clean or not all(debt) or not all(early):
        raise ValueError("Stage 1 requires C0, each D-only calibration and each initial principal group")
    return Params(np.asarray(clean), tuple(map(np.asarray, debt)), tuple(map(np.asarray, early)))

"""Generate the preregistered reports with python -m analysis.analysis."""

import argparse
import shutil
import csv
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
from statistics import median

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = ("bduf", "agile", "lean")
ITEMS = ("D1", "D2", "D3")
POLICIES = ("P0", "P1", "P2", "P3", "P4")
HORIZON = 10
RELEASES = 5
N_BOOT = 10_000
SEED = 901
TOKEN_FIELDS = ("uncached_input", "cache_read", "cache_write", "output")
VALIDATOR = Draft202012Validator(
    json.loads((ROOT / "contracts/log_schema.json").read_text()), format_checker=FormatChecker()
)


@dataclass
class Run:
    baseline: dict
    sessions: list[dict]

    @property
    def identity(self):
        return self.baseline["identity"]

    @property
    def features(self):
        return [s for s in self.sessions if s["identity"]["step_kind"] == "feature"]

    @property
    def repayments(self):
        return [s for s in self.sessions if s["identity"]["step_kind"] == "repayment"]

    @property
    def phase0(self):
        return sum(tokens(s) for s in self.sessions if s["identity"]["step_kind"] == "phase0")

    @property
    def cumulative(self):
        """Index by feature count, with repayment costs included in execution order."""
        total = self.phase0
        result = [total]
        for session in self.sessions:
            kind = session["identity"]["step_kind"]
            if kind != "phase0":
                total += tokens(session)
            if kind == "feature":
                result.append(total)
        return result

    @property
    def failed(self):
        return [s["outcome"]["cr_passed"] is False for s in self.sessions
                if s["identity"]["step_kind"] != "phase0"]

    @property
    def collapsed(self):
        failed = self.failed
        return any(all(failed[i:i + 3]) for i in range(len(failed) - 2))

    @property
    def delivered(self):
        return self.sessions[-1]["outcome"]["delivered_so_far"]

    def measures(self):
        costs = [tokens(s) for s in self.features]
        cum = self.cumulative
        return {
            "phase0": self.phase0, "cum4": cum[4], "late": sum(costs[4:]),
            "cum10": cum[10],
            "structural_ratio": ratio(median([costs[i] for i in (4, 5, 8)]), median(costs[:4])),
            "growth": median((costs[j] - costs[i]) / (j - i)
                             for i, j in combinations(range(HORIZON), 2)),
            "delivered": self.delivered, "earlier_passing": self.sessions[-1]["outcome"]["earlier_passing"],
            "failed": sum(self.failed),
            "baseline_share": self.baseline["structure"]["cross_domain_function_share"],
            "baseline_sql_functions": self.baseline["structure"]["sql_function_count"],
            "cr10_share": self.features[-1]["structure"]["cross_domain_function_share"],
            "cr10_sql_functions": self.features[-1]["structure"]["sql_function_count"],
            "baseline_unparsed_sql": self.baseline["structure"]["unparsed_sql"],
            "cr10_unparsed_sql": self.features[-1]["structure"]["unparsed_sql"],
            "regressions": sum(s["outcome"]["regressions"] for s in self.sessions),
            "first_pass_successes": sum(s["outcome"]["cr_passed"] and s["outcome"]["feedback_rounds"] == 0
                                        for s in self.features),
            "feedback_rounds": sum(s["outcome"]["feedback_rounds"] for s in self.sessions),
            "usd": sum(s["usage"]["usd"] for s in self.sessions),
            "seconds": sum(s["timing"]["wall_seconds"] for s in self.sessions),
            **{field: sum(s["usage"][field] for s in self.sessions)
               for field in (*TOKEN_FIELDS, "tool_calls", "clearings_count", "tokens_cleared")},  # D-017: descriptive
            **{field: sum(s["diff"][field] for s in self.sessions if s["diff"] is not None)
               for field in ("files_changed", "modules_changed", "lines_added", "lines_deleted",
                             "docs_lines_added", "docs_lines_deleted")},
            "module_count": self.features[-1]["diff"]["module_count"],
        }


def tokens(session):
    return session["usage"]["total_tokens"]


def read_run(path):
    rows = []
    with Path(path).open(encoding="utf-8") as file:
        for index, line in enumerate(file, 1):
            try:
                row = json.loads(line)
                VALIDATOR.validate(row)
            except (ValueError, ValidationError) as error:
                message = error.message if isinstance(error, ValidationError) else str(error)
                raise ValueError(f"{path}:{index}: {message}") from error
            rows.append(row)
    if not rows or rows[0]["identity"]["step_kind"] != "baseline":
        raise ValueError(f"{path}: expected a baseline first")
    baseline, *sessions = rows
    identity = baseline["identity"]
    if identity["step_index"] != 0 or any(baseline[key] is not None for key in
                                          ("request_settings", "usage", "outcome", "diff", "transcript_path")):
        raise ValueError(f"{path}: baseline must be step zero with no session data")
    phase0 = bool(sessions and sessions[0]["identity"]["step_kind"] == "phase0")
    for step, row in enumerate(sessions, 0 if phase0 else 1):
        info = row["identity"]
        if any(info[key] != identity[key] for key in ("run_id", "experiment", "group", "scenario", "rep")):
            raise ValueError(f"{path}: run identity changed at step {step}")
        expected = ("phase0",) if step == 0 else ("feature", "repayment")
        if info["step_index"] != step or info["step_kind"] not in expected:
            raise ValueError(f"{path}: unexpected step {info}")
        usage = row["usage"]
        if usage is None or usage["total_tokens"] != sum(usage[field] for field in TOKEN_FIELDS):
            raise ValueError(f"{path}: inconsistent usage at step {step}")
        if row["outcome"] is None or (step > 0 and row["outcome"]["cr_passed"] is None):
            raise ValueError(f"{path}: missing outcome at step {step}")
        if step > 0 and row["diff"] is None:
            raise ValueError(f"{path}: missing diff at step {step}")
    return Run(baseline, sessions)


def load_runs(directory, *, pilot=False):
    runs = [read_run(path) for path in sorted(Path(directory).glob("*.jsonl"))]
    selected = [run for run in runs if run.identity["run_id"].startswith("pilot-") == pilot
                and not run.identity["run_id"].startswith("dev-")]  # D-013: development runs never analysed
    if len({run.identity["run_id"] for run in selected}) != len(selected):
        raise ValueError("Duplicate run ID")
    return selected


def ratio(numerator, denominator):
    """Leave a ratio undefined when its reference is zero."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.asarray(denominator) != 0, np.divide(numerator, denominator), np.nan)


@lru_cache
def splits(n, m):
    return np.array(list(combinations(range(n + m), n)))


def exact_u(left, right):
    """Two-sided exact permutation test of U, including tied observations."""
    left, right = np.asarray(left), np.asarray(right)
    n, m = len(left), len(right)
    if not n or not m:
        raise ValueError("Both arms need observations")
    pooled = np.concatenate((left, right))
    # Twice the midranks, so every permutation comparison uses integer arithmetic.
    ranks = 2 * (pooled[:, None] > pooled).sum(axis=1) + (pooled[:, None] == pooled).sum(axis=1) + 1
    center = n * (n + m + 1)
    observed = ranks[:n].sum()
    distribution = ranks[splits(n, m)].sum(axis=1)
    return (observed - n * (n + 1)) / 2, np.mean(abs(distribution - center) >= abs(observed - center))


def holm(p_values):
    """Adjusted p-values in the original contrast order."""
    order = np.argsort(p_values)
    adjusted = np.empty(len(order))
    adjusted[order] = np.minimum(1, np.maximum.accumulate(
        np.asarray(p_values)[order] * np.arange(len(order), 0, -1)))
    return adjusted


def interval(values):
    values = np.asarray(values)
    finite = values[np.isfinite(values)]
    return tuple(np.percentile(finite, [2.5, 97.5])) if finite.size else (None, None)


def estimate(name, value, draws):
    low, high = interval(draws)
    return {name: value, f"{name}_lo": low, f"{name}_hi": high}


class Bootstrap:
    def __init__(self, groups, seed=SEED, n_boot=N_BOOT):
        rng = np.random.default_rng(seed)
        self.groups = groups
        self.indices = {key: rng.integers(len(group), size=(n_boot, len(group)))
                        for key, group in sorted(groups.items()) if group}

    def values(self, key, metric):
        return np.asarray([metric(run) for run in self.groups[key]], dtype=float)

    def sample(self, key, metric):
        return self.values(key, metric)[self.indices[key]]

    def medians(self, key, metric):
        return np.nanmedian(self.sample(key, metric), axis=1)


def cheaper(left_cost, right_cost, left_delivered, right_delivered):
    if left_cost == right_cost:
        return "equal_cost"
    if left_cost > right_cost:
        left_delivered, right_delivered = right_delivered, left_delivered
    return "cheaper" if left_delivered >= right_delivered - 1 else "cost_delivery_tradeoff"


def contrast(boot, left, right, metric, name, *, test=True):
    a, b = boot.values(left, metric), boot.values(right, metric)
    a_draws, b_draws = boot.sample(left, metric), boot.sample(right, metric)
    a_med, b_med = median(a), median(b)
    a_delivery, b_delivery = (median(boot.values(group, lambda run: run.delivered))
                              for group in (left, right))
    test_result = {}
    if test:
        u, p = exact_u(a, b)
        test_result = {"u": u, "p": p}
    delta_draws = np.sign(a_draws[:, :, None] - b_draws[:, None, :]).mean(axis=(1, 2))
    return {
        "contrast": name, "left": left, "right": right, "n_left": len(a), "n_right": len(b),
        "left_median": a_med, "right_median": b_med,
        "left_q1": np.percentile(a, 25), "left_q3": np.percentile(a, 75),
        "right_q1": np.percentile(b, 25), "right_q3": np.percentile(b, 75),
        **estimate("median_ratio", float(ratio(a_med, b_med)),
                   ratio(np.median(a_draws, axis=1), np.median(b_draws, axis=1))),
        **estimate("cliffs_delta", np.sign(a[:, None] - b).mean(), delta_draws),
        **test_result,
        "left_delivered": a_delivery, "right_delivered": b_delivery,
        "delivery_comparison": cheaper(a_med, b_med, a_delivery, b_delivery),
    }


def family(boot, specs):
    rows = [contrast(boot, left, right, metric, name)
            for name, left, right, metric in specs if boot.groups.get(left) and boot.groups.get(right)]
    # Keep the preregistered family size in conditional analyses with empty groups.
    adjusted = holm([row["p"] for row in rows] + [1] * (len(specs) - len(rows)))
    for row, p in zip(rows, adjusted):
        row.update(p_holm=p, reject=bool(p <= 0.05))
    return rows


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if fields:
            writer.writeheader()
            writer.writerows(rows)


NO_ELIGIBLE = "no eligible CRs"


def show_no_eligible(rows):
    """Display only: a NaN cell in the debt-present table means no debt-arm CR met the D-024 condition."""
    return [{key: NO_ELIGIBLE if isinstance(value, float) and np.isnan(value) else value
             for key, value in row.items()} for row in rows]


def save_figure(plt, fig, out, name):
    """The 160 dpi PNG as before, plus 300 dpi PNG and SVG copies for the essays under out/essay/."""
    fig.savefig(out / f"{name}.png", dpi=160)
    essay = out / "essay"
    essay.mkdir(exist_ok=True)
    fig.savefig(essay / f"{name}.png", dpi=300)
    fig.savefig(essay / f"{name}.svg")
    plt.close(fig)


def touch_templates():
    templates = {item: set() for item in ITEMS}
    for path in sorted((ROOT / "crs/b").glob("B*.yaml")):
        cr = yaml.safe_load(path.read_text())
        for item in cr["debt_items"]:
            templates[item].add(cr["id"])
    return templates


def groups_for(runs, experiment, scenario, groups, include):
    return {group: [run for run in runs if run.identity["experiment"] == experiment
                    and run.identity["scenario"] == scenario and run.identity["group"] == group
                    and include(run)] for group in groups}


def table_a1(boot, scenario, population, ratings):
    rows = []
    for group, runs in boot.groups.items():
        if not runs:
            continue
        row = {"scenario": scenario, "bundle": group, "population": population,
               "runs": len(runs), "collapsed_runs": sum(run.collapsed for run in runs)}
        measures = [run.measures() for run in runs]
        for metric in measures[0]:
            values = np.asarray([m[metric] for m in measures], dtype=float)
            valid = np.isfinite(values)
            if valid.any():
                samples = np.ma.masked_invalid(values[boot.indices[group]])
                draws = np.ma.median(samples, axis=1).filled(np.nan)
                row.update(estimate(metric, median(values[valid]), draws))
                row[f"{metric}_q1"], row[f"{metric}_q3"] = np.percentile(values[valid], [25, 75])
        metrics = [ratings.get(run.identity["run_id"], {}) for run in runs]
        fidelity = [rating["faithful"] for rating in metrics if rating.get("faithful") is not None]
        row.update(fidelity_scored=len(fidelity), fidelity_compliant=sum(fidelity))
        for category in ("module boundary", "public API", "storage", "deployment", "module internals"):
            counts = [rating["decisions"][category] for rating in metrics
                      if category in rating.get("decisions", {})]
            if counts:
                for key in ("listed", "abandoned", "changed", "kept"):
                    row[f"{category}_{key}"] = sum(count[key] for count in counts)
                row[f"{category}_abandoned_share"] = float(ratio(
                    row[f"{category}_abandoned"], row[f"{category}_listed"]))
        shared = ("module boundary", "public API")
        if any(f"{category}_listed" in row for category in shared):
            for key in ("listed", "abandoned"):
                row[f"shared_{key}"] = sum(row.get(f"{category}_{key}", 0) for category in shared)
            row["shared_abandoned_share"] = float(ratio(row["shared_abandoned"], row["shared_listed"]))
        kappas = [rating["decision_kappa"] for rating in metrics if rating.get("decision_kappa") is not None]
        row["median_run_decision_kappa"] = median(kappas) if kappas else None
        rows.append(row)
    return rows


def sustained_crossing(left, right, start=0):
    """First index at which the left series is strictly lower for the rest of the horizon."""
    below = np.asarray(left) < np.asarray(right)
    indices = np.flatnonzero(np.logical_and.accumulate(below[::-1])[::-1])
    return int(indices[0]) + start if indices.size else None


def pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def figure_a1(boots, out):
    plt = pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    rows = []
    for ax, (scenario, boot) in zip(axes, boots.items()):
        ax.set(title=scenario.capitalize(), xlabel="Feature CR")
        if not all(boot.groups.values()):
            continue
        values = {group: boot.values(group, lambda run: run.cumulative) for group in BUNDLES}
        samples = {group: values[group][boot.indices[group]] for group in BUNDLES}
        reference = np.median(np.concatenate(list(values.values())), axis=0)
        ref_draws = np.median(np.concatenate(list(samples.values()), axis=1), axis=1)
        steps = np.arange(HORIZON + 1)
        medians = {group: np.median(values[group], axis=0) for group in BUNDLES}
        crossing = sustained_crossing(medians["lean"], medians["bduf"])
        for group in BUNDLES:
            point = 100 * ratio(medians[group], reference)
            draws = 100 * ratio(np.median(samples[group], axis=1), ref_draws)
            bounds = [interval(draws[:, step]) for step in steps]
            low, high = np.asarray(bounds, dtype=float).T
            line, = ax.plot(steps, point, label=group.upper())
            ax.fill_between(steps, low, high, color=line.get_color(), alpha=.15)
            rows.extend({"scenario": scenario, "bundle": group, "cr": step,
                         "percent": point[step], "lo": low[step], "hi": high[step],
                         "lean_stays_below_bduf": step == crossing} for step in steps)
        if crossing is not None:
            ax.axvline(crossing, color="gray", linestyle=":", label=f"Lean stays lower from CR {crossing}")
        ax.legend(fontsize=8)
    axes[0].set_ylabel("Percent of pooled scenario median")
    fig.suptitle("Cumulative tokens with pointwise 95% bootstrap intervals")
    save_figure(plt, fig, out, "figure_a1")
    write_csv(out / "figure_a1.csv", rows)


def features_matching(run, templates):
    return [s for s in run.features if s["identity"]["cr_id"] in templates]


def breaks(session):
    outcome = session["outcome"]
    return int(outcome["cr_passed"] is False or outcome["regressions"] > 0)


def debt_present_before(run, session, item):
    """D-024: the item's debt_status on the line before this session (the baseline line for the first)."""
    rows = [run.baseline, *run.sessions]
    index = next(i for i, row in enumerate(rows) if row is session)
    return rows[index - 1]["b"]["debt_status"][item] == "present"


def finite_median(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    return median(values) if values.size else float("nan")


def debt_transitions(runs):
    """D-024 descriptive: per experiment, scenario, group and item, sessions in which the item appeared (agent-created)
    or disappeared outside a repayment CR (agent-repaid), read from consecutive debt_status lines."""
    counts = {}
    for run in runs:
        rows = [run.baseline, *run.sessions]
        if run.baseline.get("b") is None:  # the debt checker applies to B codebases only
            continue
        for before, after in zip(rows, rows[1:]):
            for item in ITEMS:
                key = tuple(run.identity[k] for k in ("experiment", "scenario", "group")) + (item,)
                entry = counts.setdefault(key, {"runs": set(), "sessions": 0, "created": 0, "repaid": 0})
                entry["runs"].add(run.identity["run_id"])
                entry["sessions"] += 1
                was, now = (row["b"]["debt_status"][item] == "present" for row in (before, after))
                entry["created"] += not was and now
                entry["repaid"] += was and not now and after["identity"]["step_kind"] != "repayment"
    return [{"experiment": experiment, "scenario": scenario, "group": group, "item": item, "runs": len(entry["runs"]),
             "sessions": entry["sessions"], "agent_created": entry["created"], "agent_repaid": entry["repaid"]}
            for (experiment, scenario, group, item), entry in sorted(counts.items())]


def table_b1(boot, templates, *, present_only=False):
    """Stage-1 parameters by assigned codebase; with present_only (D-024 secondary), a debt-arm CR counts
    only where its item was present before it. C0 is never restricted."""
    rows, excess_draws = [], {}
    for item in ITEMS:
        group, early_key = item.lower() + "only", item.lower() + "only_initial"
        if not all(boot.groups.get(key) for key in (group, "c0", early_key)):
            continue
        touching = templates[item]

        def kept(arm, run, session, item=item):
            return arm == "c0" or not present_only or debt_present_before(run, session, item)

        def per_session(arm, pick, value):
            """value of the session pick(run) chooses, NaN where the population excludes it."""
            def metric(run):
                session = pick(run)
                return value(session) if kept(arm, run, session) else np.nan
            return metric

        first_repayment, last_repayment = (lambda run: run.repayments[0]), (lambda run: run.repayments[-1])
        early = per_session(early_key, first_repayment, tokens)
        late = per_session(group, last_repayment, tokens)
        success = {arm: per_session(arm, last_repayment, lambda s: int(s["outcome"]["cr_passed"]))
                   for arm in (group, early_key)}
        touched = lambda arm: lambda run: [s for s in features_matching(run, touching) if kept(arm, run, s)]
        event_counts = {arm: lambda run, arm=arm: sum(map(breaks, touched(arm)(run))) for arm in (group, "c0")}
        opportunities = {arm: lambda run, arm=arm: len(touched(arm)(run)) for arm in (group, "c0")}
        counts = {arm: int(boot.values(arm, metric).sum()) for arm, metric in event_counts.items()}
        totals = {arm: int(boot.values(arm, metric).sum()) for arm, metric in opportunities.items()}
        rate = (max(0, counts[group] / totals[group] - counts["c0"] / totals["c0"])
                if totals[group] else float("nan"))
        # C0 is unrestricted, so its opportunities are always len(touching); with no restriction the scale is 1.
        scale = ratio(len(touching), boot.sample(group, opportunities[group]).mean(axis=1))
        rate_draws = np.maximum(0, (boot.sample(group, event_counts[group]).mean(axis=1) * scale
                                    - boot.sample("c0", event_counts["c0"]).mean(axis=1)) / len(touching))
        get_sum = lambda run: sum(map(tokens, features_matching(run, touching)))
        debt_sum = lambda run: get_sum(run) if len(touched(group)(run)) == len(touching) else np.nan
        excess_draws[item] = boot.medians(group, debt_sum) - boot.medians("c0", get_sum)
        early_cost = finite_median(boot.values(early_key, early))
        late_cost = finite_median(boot.values(group, late))
        for template in sorted(touching):
            matching = {template}
            pick = lambda run: features_matching(run, matching)[0]
            cost = {arm: per_session(arm, pick, tokens) for arm in ("c0", group)}
            event = {arm: per_session(arm, pick, breaks) for arm in ("c0", group)}
            base, debt = (finite_median(boot.values(arm, cost[arm])) for arm in ("c0", group))
            base_draws, debt_draws = (boot.medians(arm, cost[arm]) for arm in ("c0", group))
            row = {
                "item": item, "template": template,
                **estimate("c0", base, base_draws),
                **estimate("excess", debt - base, debt_draws - base_draws),
                **estimate("relative_excess", float(ratio(debt - base, base)),
                           ratio(debt_draws - base_draws, base_draws)),
                **estimate("principal_initial", early_cost, boot.medians(early_key, early)),
                **estimate("principal_post", late_cost, boot.medians(group, late)),
                **estimate("principal_ratio", float(ratio(late_cost, early_cost)),
                           ratio(boot.medians(group, late), boot.medians(early_key, early))),
                **estimate("repayment_success",
                           np.nanmean(np.concatenate([boot.values(arm, success[arm]) for arm in (group, early_key)])),
                           np.nanmean(np.concatenate([boot.sample(arm, success[arm]) for arm in (group, early_key)], axis=1), axis=1)),
                **estimate("post_repayment_success", np.nanmean(boot.values(group, success[group])),
                           np.nanmean(boot.sample(group, success[group]), axis=1)),
                **estimate("initial_repayment_success", np.nanmean(boot.values(early_key, success[early_key])),
                           np.nanmean(boot.sample(early_key, success[early_key]), axis=1)),
                **estimate("breakage_rate", rate, rate_draws),
                "template_breaks": int(np.nansum(boot.values(group, event[group]))),
                "template_c0_breaks": int(boot.values("c0", event["c0"]).sum()),
                "touching_breaks": counts[group], "touching_c0_breaks": counts["c0"],
                "touching_crs": totals[group], "touching_c0_crs": totals["c0"],
                "breakage_stress_rate": (min(1, 3 / totals[group]) if totals[group] else float("nan"))
                if counts[group] == 0 else rate,
                **{f"{field}_{arm}": finite_median(boot.values(key, per_session(key, pick, lambda s, f=field: s["usage"][f])))
                   for field in ("clearings_count", "tokens_cleared") for arm, key in (("c0", "c0"), ("debt", group))},  # D-017
            }
            if present_only:
                row.update(population="debt_present",
                           debt_crs_kept=int(np.isfinite(boot.values(group, cost[group])).sum()),
                           debt_crs_assigned=len(boot.groups[group]))
            rows.append(row)
    return rows, excess_draws


def read_model_csv(directory, name, columns):
    """Read the model CSV interface, also used by the synthetic model fixture."""
    with (directory / name).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = set(columns) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{name}: missing columns {sorted(missing)}")
        return list(reader)


def verdict(intervals, limit=.15):
    if any(lo > limit or hi < -limit for lo, hi in intervals):
        return "refuted"
    if all(-limit <= lo <= hi <= limit for lo, hi in intervals):
        return "supported"
    return "inconclusive"


def model_reports(directory, out, measured_b1):
    """Render the WP10 CSVs and add measured medians to Table B1."""
    trajectories = read_model_csv(directory, "figure_b1.csv", (
        "profile", "policy", "release", "expected_cum", "predictive_low", "predictive_high"))
    policies = read_model_csv(directory, "table_b2.csv", (
        "profile", "policy", "expected_cum_5", "probability_best", "break_even_release",
        "expected_security_findings", "expected_breakages"))
    grid = read_model_csv(directory, "figure_b2.csv", ("q1", "q2", "winner", "probability_best"))
    parameters = read_model_csv(directory, "table_b1.csv", ("item", "template", "base", "excess"))
    medians = {(row["item"], row["template"]): row for row in measured_b1}
    write_csv(out / "table_b1.csv", [
        {"item": row["item"], "template": row["template"],
         **{f"model_{key}": value for key, value in row.items() if key not in ("item", "template")},
         **medians.get((row["item"], row["template"]), {})} for row in parameters
    ])

    plt = pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    for profile, ax in zip(("Q-feature", "Q-maint"), axes):
        for policy in POLICIES:
            series = sorted((int(row["release"]), float(row["expected_cum"]),
                             float(row["predictive_low"]), float(row["predictive_high"]))
                            for row in trajectories if (row["profile"], row["policy"]) == (profile, policy))
            if [r[0] for r in series] != list(range(1, RELEASES + 1)):
                raise ValueError(f"{profile}/{policy}: expected releases 1–{RELEASES}")
            x, y, low, high = np.array(series).T
            line, = ax.plot(x, y, label=policy)
            ax.fill_between(x, low, high, alpha=.12, color=line.get_color())
        ax.set(title=profile, xlabel="Release", xticks=range(1, RELEASES + 1))
        ax.legend()
    axes[0].set_ylabel("Cumulative tokens")
    fig.suptitle("Expected cumulative tokens with 90% predictive intervals")
    save_figure(plt, fig, out, "figure_b1")
    write_csv(out / "figure_b1.csv", trajectories)

    expected_grid = {(q1 / 100, q2 / 100) for q1 in range(10, 61, 10) for q2 in (5, 10, 15, 20)}
    if len(grid) != len(expected_grid) or {(float(row["q1"]), float(row["q2"])) for row in grid} != expected_grid:
        raise ValueError("Figure B2 requires the 24 preregistered grid profiles")
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    colors = dict(zip(POLICIES, plt.get_cmap("tab10").colors))
    for row in grid:
        x, y, winner = float(row["q1"]), float(row["q2"]), row["winner"]
        probability = float(row["probability_best"])
        ax.scatter(x, y, marker="s", s=650, color=colors.get(winner, "lightgray"),
                   alpha=.25 + .75 * probability)
        ax.text(x, y, winner or "—", ha="center", va="center")
    ax.set(xlabel="q1", ylabel="q2 = q3", xlim=(.045, .655), ylim=(.02, .23),
           title="Winning policy by profile (shade indicates probability of being best)")
    save_figure(plt, fig, out, "figure_b2")
    write_csv(out / "figure_b2.csv", grid)
    write_csv(out / "table_b2.csv", policies)

    validation = read_model_csv(directory, "table_b3.csv", ("h_b5",))
    rows = [row for row in validation if row.get("release") == str(RELEASES)]
    if not rows:
        write_csv(out / "table_b3.csv", [{"h_b5": "validation unavailable"}])
    else:
        intervals = [(float(row["relative_error_low"]), float(row["relative_error_high"])) for row in rows]
        result = verdict(intervals) if {row["policy"] for row in rows} == {"P0", "P4"} else "inconclusive"
        for row in rows:
            row.update(h_b5=result, reporting="predictions" if result == "supported" else "worked_examples")
        write_csv(out / "table_b3.csv", rows)

    summaries = []
    for profile in ("Q-feature", "Q-maint"):
        by_release = {
            release: {row["policy"]: float(row["expected_cum"]) for row in trajectories
                      if row["profile"] == profile and int(row["release"]) == release}
            for release in (1, RELEASES)
        }
        summaries.append({
            "population": "model", "hypothesis": "H-B2", "profile": profile,
            "descriptive_pattern": by_release[1]["P0"] == min(by_release[1].values()) and
            by_release[RELEASES]["P0"] == max(by_release[RELEASES].values()),
        })
    for policy in (*POLICIES, ""):
        summaries.append({"population": "model", "hypothesis": "H-B4",
                          "winner": policy or "none", "grid_share": sum(
                              row["winner"] == policy for row in grid) / len(grid)})
    return summaries


def analyze(results, model, out, *, ratings=None):
    """Report primary and conditional populations, excluding pilot runs."""
    out, model = Path(out), Path(model)
    out.mkdir(parents=True, exist_ok=True)
    ratings = ratings or {}
    runs = load_runs(results)
    if not runs:
        raise ValueError(f"{results}: no non-pilot runs")
    templates = touch_templates()
    calibration_templates = {f"B{i:02}" for i in range(1, HORIZON + 1)}
    for run in runs:
        info = run.identity
        feature_ids = [s["identity"]["cr_id"] for s in run.features]
        if info["scenario"] == "initial_principal":
            complete = len(run.sessions) == len(run.repayments) == 1
        else:
            complete = len(feature_ids) == HORIZON and len(set(feature_ids)) == HORIZON
            if info["experiment"] == "B":
                complete &= set(feature_ids) == calibration_templates
                expected = 0 if info["group"] in ("c0", "cdebt_p0") else (
                    2 if info["group"] == "cdebt_p4" else 1)
                complete &= len(run.repayments) == expected
        if not complete:
            raise ValueError(f"{info['run_id']}: incomplete or invalid run")

    total = lambda run: run.cumulative[HORIZON]
    late = lambda run: sum(map(tokens, run.features[4:]))
    a_specs = [(hyp + "_" + opponent, "lean", opponent, metric)
               for hyp, metric in (("H-A1", total), ("H-A2", late))
               for opponent in ("bduf", "agile")]
    def touching_cost(touching):
        return lambda run: sum(map(tokens, features_matching(run, touching)))

    b_specs = [(f"H-B3_{item}", item.lower() + "only", "c0", touching_cost(templates[item]))
               for item in ITEMS]
    b_specs.append(("validation_P4_vs_P0", "cdebt_p4", "cdebt_p0", total))

    table_a, contrasts_a, contrasts_b, summaries = [], [], [], []
    for population, include in (
        ("primary", lambda run: True),
        ("no_failed_cr", lambda run: not any(run.failed)),
        ("fidelity_compliant", lambda run: ratings.get(run.identity["run_id"], {}).get("faithful") is True),
    ):
        a_boots = {scenario: Bootstrap(groups_for(runs, "A", scenario, BUNDLES, include))
                   for scenario in ("stable", "volatile")}
        for scenario, boot in a_boots.items():
            table_a.extend(table_a1(boot, scenario, population, ratings))
        volatile = family(a_boots["volatile"], a_specs)
        for row in volatile:
            row.update(population=population, scenario="volatile",
                       favours_lean=bool(row["reject"] and row["left_median"] < row["right_median"]))
        contrasts_a.extend(volatile)
        for hyp in ("H-A1", "H-A2"):
            relevant = [row for row in volatile if row["contrast"].startswith(hyp)]
            if len(relevant) == 2:
                supported = all(row["favours_lean"] and
                                (hyp == "H-A2" or row["delivery_comparison"] == "cheaper")
                                for row in relevant)
                summaries.append({"population": population, "hypothesis": hyp, "supported": supported})

        stable = a_boots["stable"]
        if all(stable.groups.values()):
            rows = [contrast(stable, "bduf", other, metric, f"H-A4_{name}_vs_{other}", test=False)
                    for name, metric, opponents in (("late", late, ("agile", "lean")),
                                                    ("total", total, ("lean",)))
                    for other in opponents]
            for row in rows:
                row.update(population=population, scenario="stable")
            contrasts_a.extend(rows)
            summaries.append({"population": population, "hypothesis": "H-A4",
                              "descriptive_pattern": all(row["median_ratio"] < 1 for row in rows[:2])
                              and rows[-1]["median_ratio"] <= 1})

        if population == "fidelity_compliant":
            continue
        b_groups = groups_for(runs, "B", "calibration", ("c0", "d1only", "d2only", "d3only"), include)
        b_groups.update(groups_for(runs, "B", "validation", ("cdebt_p0", "cdebt_p4"), include))
        b_groups.update({group + "_initial": entries for group, entries in
                         groups_for(runs, "B", "initial_principal", ("d1only", "d2only", "d3only"), include).items()})
        b_boot = Bootstrap(b_groups)
        for row in family(b_boot, b_specs):
            row.update(population=population)
            if row["contrast"].startswith("H-B3"):
                row["positive_excess"] = bool(row["reject"] and row["left_median"] > row["right_median"])
            contrasts_b.append(row)

        if population == "primary":
            if any(boot.indices for boot in a_boots.values()):
                figure_a1(a_boots, out)
            b1, excess = table_b1(b_boot, templates)
            write_csv(out / "table_b1.csv", b1)
            write_csv(out / "table_b1_debt_present.csv",  # D-024
                      show_no_eligible(table_b1(b_boot, templates, present_only=True)[0]))
            write_csv(out / "debt_transitions.csv", debt_transitions(runs))  # D-024
            if all(item in excess for item in ITEMS):
                b3_row = interval(ratio(excess["D3"], b_boot.medians("c0", touching_cost(templates["D3"]))))
                lo, hi = b3_row
                summaries.append({
                    "population": population, "hypothesis": "H-B3",
                    "probability_d1_gt_d2_gt_d3": np.mean((excess["D1"] > excess["D2"]) & (excess["D2"] > excess["D3"])),
                    "d3_relative_excess_lo": lo, "d3_relative_excess_hi": hi,
                    "d3_description": "near_zero" if lo is not None and -.05 <= lo <= hi <= .05 else "inconclusive",
                })
            if model.exists():
                summaries.extend(model_reports(model, out, b1))

    for name, rows in (("table_a1", table_a), ("contrasts_a", contrasts_a), ("contrasts_b", contrasts_b),
                       ("hypotheses", summaries)):
        write_csv(out / f"{name}.csv", rows)

    run_rows = []
    for run in runs:
        row = {key: run.identity[key] for key in ("run_id", "experiment", "scenario", "group", "rep")}
        row.update(delivered=run.delivered, collapsed=run.collapsed, failed=sum(run.failed),
                   baseline_share=run.baseline["structure"]["cross_domain_function_share"])
        if run.features:
            row.update(run.measures())
            row.update({f"cum{i}": value for i, value in enumerate(run.cumulative)})
        run_rows.append(row)
    write_csv(out / "runs.csv", run_rows)
    (out / "essay").mkdir(exist_ok=True)
    for name in ("table_a1", "table_b1", "table_b2", "table_b3"):
        if (out / f"{name}.csv").exists():
            shutil.copyfile(out / f"{name}.csv", out / "essay" / f"{name}.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--model", type=Path, default=ROOT / "model/out")
    parser.add_argument("--out", type=Path, default=ROOT / "analysis/out")
    parser.add_argument("--ratings", type=Path, help=(
        "JSON keyed by run ID, containing faithful (boolean), decisions (WP8 consensus counts) "
        "and decision_kappa (number), where available"))
    args = parser.parse_args()
    ratings = json.loads(args.ratings.read_text()) if args.ratings else None
    analyze(args.results, args.model, args.out, ratings=ratings)


if __name__ == "__main__":
    main()

"""Produce the Experiment B CSVs from stage-1 and optional validation JSONL logs."""
import argparse
import csv
from dataclasses import replace
from pathlib import Path

import numpy as np

from .params import ITEMS, TEMPLATES, TOUCH, _check_steps, _read_runs, from_logs
from .simulate import (
    FEATURES, RELEASES, SCHEDULES, Settings, break_even, make_histories,
    profiles, simulate, stack_estimates,
)

POLICIES = tuple(SCHEDULES)


def _write(directory, name, rows):
    with (directory / f"{name}.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _interval(row, key, samples, limits=(2.5, 97.5)):
    row[key + "_low"], row[key + "_high"] = np.percentile(samples, limits)


def _table_b1(point, bootstrap):
    rows = []
    for template, label in enumerate(TOUCH):
        row = dict(template=TEMPLATES[template], item=ITEMS[label - 1] if label else "",
                   base=point.base[template], excess=point.excess[template])
        for name in ("base", "excess"):
            _interval(row, name, getattr(bootstrap, name)[:, template])
        for name in ("initial", "late", "principal_ratio", "success", "breakage"):
            if label:
                row[name] = getattr(point, name)[label - 1]
                _interval(row, name, getattr(bootstrap, name)[:, label - 1])
            else:
                row.update({name: "", name + "_low": "", name + "_high": ""})
        for name in ("events", "clean_events", "opportunities", "clean_opportunities"):
            row[name] = getattr(point, name)[label - 1] if label else ""
        rows.append(row)
    return rows


def _validation(paths, estimates, rng, histories_per_draw):
    histories = make_histories(rng, (len(estimates.base), histories_per_draw))
    measured = {"P0": [], "P4": []}
    for identity, rows in _read_runs(paths, {"validation"}):
        policy = {"cdebt_p0": "P0", "cdebt_p4": "P4"}[identity["group"]]
        expected = []
        cost = 0
        cumulative = []
        for release in range(1, RELEASES + 1):
            if release in SCHEDULES[policy]:
                expected.append("R-" + ITEMS[SCHEDULES[policy][release]])
            expected.extend(TEMPLATES[(release - 1) * FEATURES:release * FEATURES])
        _check_steps(identity, rows, expected)
        features = 0
        for row in rows:
            cost += row["usage"]["total_tokens"]
            if row["identity"]["step_kind"] == "feature":
                features += 1
                if features % FEATURES == 0:
                    cumulative.append(cost)
        measured[policy].append(cumulative)
    if not any(measured.values()):
        return [], None

    predicted, observed, rows = {}, {}, []
    verdicts = []
    residual = None
    draw_indices = rng.integers(len(estimates.base), size=10_000)
    for policy, runs in measured.items():
        if not runs:
            continue
        runs = np.asarray(runs)
        samples = simulate(estimates, histories, policy).cumulative.mean(axis=1)
        predicted[policy], observed[policy] = samples.mean(axis=0), runs.mean(axis=0)
        observed_boot = runs[rng.integers(len(runs), size=(10_000, len(runs)))].mean(axis=1)
        if np.any(observed_boot == 0):
            raise ValueError(f"{policy}: relative validation error requires positive observed costs")
        errors = (samples[draw_indices] - observed_boot) / observed_boot
        for release, (pred, obs) in enumerate(zip(predicted[policy], observed[policy]), 1):
            row = dict(policy=policy, release=release, predicted=pred, observed=obs,
                       observed_minus_predicted=obs - pred, relative_error=(pred - obs) / obs)
            _interval(row, "relative_error", errors[:, release - 1])
            rows.append(row)
        low, high = row["relative_error_low"], row["relative_error_high"]
        if low >= -.15 and high <= .15:
            verdicts.append("supported")
        elif high < -.15 or low > .15:
            verdicts.append("refuted")
        else:
            verdicts.append("inconclusive")
        if policy == "P0":
            residual = row["observed_minus_predicted"] / RELEASES
    verdict = "inconclusive"
    if "refuted" in verdicts:
        verdict = "refuted"
    elif verdicts == ["supported", "supported"]:
        verdict = "supported"
    for row in rows:
        index = row["release"] - 1
        row["h_b5"] = verdict
        for key, costs in (("predicted", predicted), ("observed", observed)):
            row[f"{key}_p4_minus_p0_sign"] = (
                int(np.sign(costs["P4"][index] - costs["P0"][index])) if len(costs) == 2 else ""
            )
    return rows, residual


def _profile_rows(profile, shares, estimates, zero_event_mask, settings, rng, histories_per_draw):
    histories = make_histories(rng, (len(estimates.base), histories_per_draw), shares, settings)
    results = [simulate(estimates, histories, policy, settings, zero_event_mask=zero_event_mask)
               for policy in POLICIES]
    totals = np.stack([result.cumulative.mean(axis=1) for result in results], axis=-1)
    means = totals.mean(axis=0)
    final = totals[:, -1]
    # Exactly equal lowest costs each satisfy the definition of being best.
    best_prob = (final == final.min(axis=1, keepdims=True)).mean(axis=0)
    top = int(means[-1].argmin())
    second_per_draw = np.delete(final, top, axis=1).min(axis=1)
    margin_probability = (final[:, top] < .95 * second_per_draw).mean()
    winner = POLICIES[top] if margin_probability >= .8 else ""

    figure_1, table_2 = [], []
    for index, (policy, result) in enumerate(zip(POLICIES, results)):
        row = dict(profile=profile, policy=policy, expected_cum_1=means[0, index],
                   expected_cum_5=means[-1, index],
                   probability_best=best_prob[index],
                   break_even_release=break_even(means[:, 0], means[:, index]),
                   expected_breakages=result.breakages.mean(),
                   expected_security_findings=result.security.mean(),
                   tied_with_lowest=means[-1, index] <= 1.05 * means[-1, top])
        row["h_b1_best"] = row["tied_with_lowest"] and best_prob[index] >= .5
        table_2.append(row)
        if not profile.startswith("grid-"):
            for release, cost in enumerate(means[:, index], 1):
                band = dict(profile=profile, policy=policy, release=release, expected_cum=cost)
                _interval(band, "predictive", result.cumulative[..., release - 1], (5, 95))
                figure_1.append(band)

    figure_2 = dict(profile=profile, **{f"q{i}": value for i, value in enumerate(shares)},
                    winner=winner, lowest_expected_policy=POLICIES[top],
                    probability_best=best_prob[top], margin_probability=margin_probability)
    return figure_1, figure_2, table_2


def run(paths, out, *, draws=2_000, histories_per_draw=50, seed=82, settings=Settings(),
        residual_adjusted=False):
    if draws < 1 or histories_per_draw < 1:
        raise ValueError("Draw and history counts must be positive")
    paths = list(paths)
    out = Path(out)
    params = from_logs(paths)
    streams = np.random.SeedSequence(seed).spawn(4)
    parameter_rng, measurement_rng, validation_rng, history_rng = map(np.random.default_rng, streams)
    point = params.estimate()
    estimates = stack_estimates([params.estimate(parameter_rng) for _ in range(draws)])
    table_3, residual = _validation(paths, estimates, validation_rng, histories_per_draw)
    if residual_adjusted:
        if residual is None:
            raise ValueError("Residual adjustment requires P0 validation runs")
        settings = replace(settings, residual_per_release=residual)
    bootstrap = stack_estimates([params.estimate(measurement_rng) for _ in range(10_000)])

    figure_1, figure_2, table_2 = [], [], []
    for profile, shares in profiles().items():
        bands, grid_row, policies = _profile_rows(
            profile, shares, estimates, point.events == 0, settings, history_rng, histories_per_draw
        )
        figure_1.extend(bands)
        if profile.startswith("grid-"):
            figure_2.append(grid_row)
        table_2.extend(policies)

    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("figure_b1", figure_1), ("figure_b2", figure_2),
                       ("table_b1", _table_b1(point, bootstrap)), ("table_b2", table_2)):
        _write(out, name, rows)
    # Always replace the report so an earlier run's validation cannot survive here.
    if not table_3:
        table_3 = [dict(policy="", release="", predicted="", observed="",
                        observed_minus_predicted="", relative_error="",
                        relative_error_low="", relative_error_high="",
                        h_b5="validation unavailable", predicted_p4_minus_p0_sign="",
                        observed_p4_minus_p0_sign="")]
    _write(out, "table_b3", table_3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("out"))
    parser.add_argument("--seed", type=int, default=82)
    parser.add_argument("--extend-principal", action="store_true")
    parser.add_argument("--rule-of-three", action="store_true")
    parser.add_argument("--multi-touch", action="store_true")
    parser.add_argument("--arrangement", choices=("random", "clustered", "dispersed"), default="random")
    parser.add_argument("--budget-two", action="store_true")
    parser.add_argument("--residual-adjusted", action="store_true")
    args = parser.parse_args()
    settings = Settings(args.extend_principal, args.rule_of_three, args.multi_touch,
                        args.arrangement, 2 if args.budget_two else None)
    run(args.logs, args.out, seed=args.seed, settings=settings,
        residual_adjusted=args.residual_adjusted)

"""Simulate preregistered power or project the pilot cost and throughput."""

import argparse
import json
from datetime import datetime
from math import sqrt

import numpy as np

from analysis.analysis import ROOT, exact_u, holm, load_runs

MAIN_SESSIONS = {"A": 384, "B": 408}


def lognormal_ratio(d, sigma):
    """Mean multiplier giving raw-scale Cohen's d for equal log-scale SD."""
    # For equal log SD the two SDs scale with their respective means.
    cv = sqrt(np.expm1(sigma**2))
    t = d * cv / sqrt(2)
    if not 0 <= t < 1 or sigma <= 0:
        raise ValueError("Invalid sigma or unattainable effect size")
    return (1 + t * sqrt(2 - t**2)) / (1 - t**2)


def simulate_power(trials=10_000, seed=902, sigma=.30):
    """Estimate power under correlated log-normal run outcomes.

    A total and late log costs have correlation .75 and the same raw-scale d.
    B shares C0 draws across the interest contrasts and uses independent
    validation groups. A assumes equal delivery in every group.
    """
    if trials < 1:
        raise ValueError("trials must be positive")
    rng = np.random.default_rng(seed)
    results = []
    for d in (1.5, 2, 3):
        factor = lognormal_ratio(d, sigma)
        # A total and late need separate variation, with a shared run-level component.
        a = rng.lognormal(0, sigma, size=(trials, 3, 6, 2))
        a[..., 1] = np.exp(.75 * np.log(a[..., 0]) + sqrt(1 - .75**2) * np.log(a[..., 1]))
        a[..., 1] *= 2  # Set a larger typical scale for total cost than for late cost.
        a[:, 1:] *= factor
        b = rng.lognormal(0, sigma, size=(trials, 6, 6))
        b[:, 1:4] *= factor
        b[:, 4] /= factor
        reject_a = np.zeros(4, dtype=int)
        reject_b = np.zeros(4, dtype=int)
        a1 = a2 = b_all = 0
        for a_trial, b_trial in zip(a, b):
            a_tests = [exact_u(a_trial[0, :, metric], a_trial[group, :, metric])
                       for metric in (1, 0) for group in (1, 2)]
            b_tests = [exact_u(b_trial[group], b_trial[0]) for group in (1, 2, 3)]
            b_tests.append(exact_u(b_trial[4], b_trial[5]))
            a_wins = (holm([p for _, p in a_tests]) <= .05) & (
                np.median(a_trial[0], axis=0)[::-1].repeat(2)
                < np.median(a_trial[1:], axis=1).T[::-1].ravel())
            b_medians = np.median(b_trial, axis=1)
            b_wins = (holm([p for _, p in b_tests]) <= .05) & np.r_[
                b_medians[1:4] > b_medians[0], b_medians[4] < b_medians[5]]
            reject_a += a_wins
            reject_b += b_wins
            a1 += a_wins[:2].all()
            a2 += a_wins[2:].all()
            b_all += b_wins.all()
        results.append({"d": d, "trials": trials, "log_sigma": sigma, "seed": seed,
                        "a_contrast_power": (reject_a / trials).tolist(),
                        "b_contrast_power": (reject_b / trials).tolist(),
                        "h_a1_power": a1 / trials, "h_a2_power": a2 / trials,
                        "family_b_all_power": b_all / trials})
    return results


def project_cost(pilot_runs, planned_sessions, *, sustained_429, elapsed_hours=None):
    """Apply gate criterion 5 using actual spend and elapsed pilot wall time."""
    if planned_sessions <= 0:
        raise ValueError("planned_sessions must be positive")
    sessions = [session for run in pilot_runs for session in run.sessions]
    if not sessions:
        raise ValueError("No pilot sessions")
    cost = sum(session["usage"]["usd"] for session in sessions)
    if elapsed_hours is None:
        starts = [datetime.fromisoformat(session["timing"]["started_at"]) for session in sessions]
        ends = [datetime.fromisoformat(session["timing"]["ended_at"]) for session in sessions]
        elapsed_hours = (max(ends) - min(starts)).total_seconds() / 3600
    if elapsed_hours <= 0:
        raise ValueError("Elapsed pilot time must be positive")
    per_session = cost / len(sessions)
    throughput = len(sessions) / elapsed_hours
    projected_usd = planned_sessions * per_session
    projected_hours = planned_sessions / throughput
    return {"pilot_sessions": len(sessions), "planned_sessions": planned_sessions,
            "usd_per_session": per_session, "sessions_per_hour": throughput,
            "projected_usd": projected_usd, "projected_hours": projected_hours,
            "sustained_429": sustained_429,
            "gate_5_pass": projected_usd <= 80 and projected_hours <= 24 and not sustained_429}


CAP_STOPS = {"tool_cap", "token_cap", "output_cap", "context_cap", "cost_cap"}


def cap_gate(pilot_runs, limit=0.10):
    """Gate criterion (D-011): a cap ends at most 10% of sessions in every group."""
    by_group = {}
    for run in pilot_runs:
        for session in run.sessions:
            if session["outcome"] is not None:
                n, capped = by_group.get(run.identity["group"], (0, 0))
                by_group[run.identity["group"]] = n + 1, capped + (session["outcome"]["stop_reason"] in CAP_STOPS)
    shares = {group: capped / n for group, (n, capped) in sorted(by_group.items())}
    return {"cap_share_by_group": shares, "gate_caps_pass": all(v <= limit for v in shares.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    power = commands.add_parser("power")
    power.add_argument("--trials", type=int, default=10_000)
    power.add_argument("--seed", type=int, default=902)
    power.add_argument("--sigma", type=float, default=.30)
    gate = commands.add_parser("pilot")
    gate.add_argument("--results", default=ROOT / "results")
    gate.add_argument("--experiment", choices=("A", "B"))
    gate.add_argument("--planned-sessions", type=int)
    gate.add_argument("--elapsed-hours", type=float)
    gate.add_argument("--sustained-429", action=argparse.BooleanOptionalAction, required=True)
    args = parser.parse_args()
    if args.command == "power":
        result = simulate_power(args.trials, args.seed, args.sigma)
    else:
        pilot = load_runs(args.results, pilot=True)
        if args.experiment:
            pilot = [run for run in pilot if run.identity["experiment"] == args.experiment]
        default = MAIN_SESSIONS[args.experiment] if args.experiment else sum(MAIN_SESSIONS.values())
        result = project_cost(pilot, default if args.planned_sessions is None else args.planned_sessions,
                              elapsed_hours=args.elapsed_hours, sustained_429=args.sustained_429)
        result.update(cap_gate(pilot))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

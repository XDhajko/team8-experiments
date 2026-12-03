"""Write deterministic, schema-valid synthetic runs and WP10-format model CSVs."""

import argparse
from itertools import product
import json
from pathlib import Path

from analysis.analysis import BUNDLES, ITEMS, POLICIES, RELEASES, touch_templates, write_csv


def run_rows(experiment, scenario, group, rep, schedule, *, pilot=False):
    """Build snapshots from (CR ID, tokens, passing, new regressions) records."""
    run_id = f"{'pilot-' if pilot else ''}{experiment}-{scenario}-{group}-r{rep}"
    prior = passed_before = 0
    for step, (cr, cost, passing, regressions) in enumerate(
        [("baseline", 0, None, 0), *schedule]
    ):
        kind = ("baseline" if cr == "baseline" else "phase0" if cr is None else
                "repayment" if cr.startswith("R-") else "feature")
        baseline = kind == "baseline"
        index = step - (schedule[0][0] is None and not baseline)
        earlier_passing = passed_before - regressions
        snapshot_delivery = earlier_passing + int(bool(passing))
        timestamp = f"2026-12-03T00:{step:02}:00Z"
        yield {
            "identity": dict(run_id=run_id, experiment=experiment, group=group, scenario=scenario,
                             rep=rep, step_index=index, cr_id=None if baseline else cr,
                             step_kind=kind, image_digest="fixture", commit_before="fixture",
                             commit_after="fixture", harness_version="fixture"),
            "request_settings": None if baseline else dict(
                model="claude-haiku-5-5", effort="medium", thinking="adaptive",
                prompt_hash="fixture", tools_hash="fixture", context_editing="fixture"),
            "usage": None if baseline else dict(
                uncached_input=cost - 3 * (cost // 5), cache_read=cost // 5,
                cache_write=cost // 5, output=cost // 5, total_tokens=cost,
                requests=1, tool_calls=1, usd=cost / 1_000_000, per_request=[{}],
                infra_attempt_tokens=0, clearings_count=0, tokens_cleared=0),
            "outcome": None if baseline else dict(
                stop_reason="done" if passing is not False else "feedback_exhausted",
                feedback_rounds=0 if passing is not False else 2, cr_passed=passing,
                failing_tests=[] if passing is not False else ["acceptance.py::test_fixture"],
                earlier_passing=earlier_passing, earlier_total=prior,
                delivered_so_far=snapshot_delivery, regressions=regressions,
                infra_restarts=0, eval_seconds=1, eval_timed_out=False,
                phase0_code_change=False if passing is None else None),
            "diff": None if baseline else dict(
                files_changed=1, modules_changed=1, module_count=5, lines_added=6,
                lines_deleted=3, docs_lines_added=2, docs_lines_deleted=1),
            "structure": dict(
                cross_domain_function_share=.4 if baseline else (.2 if group == "lean" else .4),
                sql_function_count=10, boundary_violation_rate=None if experiment == "A" else .2,
                cross_sql_rate=None if experiment == "A" else .2, unparsed_sql=0,
                cc_mean=2, cc_max=3, loc=500, unmapped_tables=[]),
            "b": None if experiment == "A" else dict(
                debt_status={item: "present" if group in (item.lower() + "only", "cdebt_p0")
                             else "resolved" for item in ITEMS}, security_check_failed=False,
                security_check_source="probe"),
            "timing": dict(started_at=timestamp, ended_at=f"2026-12-03T00:{step:02}:01Z", wall_seconds=1),
            "transcript_path": None if baseline else f"results/transcripts/{run_id}/{index}.json",
        }
        if kind in ("feature", "repayment"):
            prior += 1
            passed_before = snapshot_delivery


def write_run(directory, rows):
    baseline, *sessions = rows
    path = directory / f"{baseline['identity']['run_id']}.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in [baseline, *sessions]), encoding="utf-8")
    return path


def synthetic_logs(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    ratings = {}
    touching = touch_templates()
    for scenario, group, rep in product(("volatile", "stable"), BUNDLES, range(1, 7)):
        base = {"volatile": {"lean": 100, "bduf": 220, "agile": 190},
                "stable": {"lean": 110, "bduf": 85, "agile": 130}}[scenario][group]
        schedule = [(None, 20, None, 0)] if group != "agile" else []
        for cr in range(1, 11):
            cr_id = f"A{cr:02}" + (scenario[0] if 5 <= cr <= 9 else "")
            passing = not (rep == 1 and group == "agile" and 3 <= cr <= 5)
            schedule.append((cr_id, base + cr * 2 + rep, passing, 0))
        path = write_run(directory, run_rows("A", scenario, group, rep, schedule))
        ratings[path.stem] = {"faithful": rep != 1, "decision_kappa": .8} if group != "agile" else {"faithful": True}
        if group != "agile":
            ratings[path.stem]["decisions"] = {"public API": {
                "listed": 3, "kept": 1 if group == "bduf" else 3,
                "abandoned": 2 if group == "bduf" else 0, "changed": 0,
            }}

    for group, rep in product(("c0", "d1only", "d2only", "d3only"), range(1, 7)):
        item = group[:2].upper()
        schedule = []
        for cr in range(1, 11):
            template = f"B{cr:02}"
            extra = {"D1": 80, "D2": 40, "D3": 0}.get(item, 0) if template in touching.get(item, ()) else 0
            failed_and_regressed = item == "D1" and rep == 1 and cr == 2
            schedule.append((template, 100 + rep + extra, not failed_and_regressed, int(failed_and_regressed)))
        if item in ITEMS:
            schedule.append((f"R-{item}", 60, True, 0))
            write_run(directory, run_rows("B", "initial_principal", group, rep, [(f"R-{item}", 30, True, 0)]))
        write_run(directory, run_rows("B", "calibration", group, rep, schedule))

    for policy, rep in product(("p0", "p4"), range(1, 7)):
        schedule = [(f"B{cr:02}", (150 if policy == "p0" else 115) + rep, True, 0) for cr in range(1, 11)]
        if policy == "p4":
            schedule.insert(4, ("R-D2", 30, True, 0))
            schedule.insert(0, ("R-D1", 30, True, 0))
        write_run(directory, run_rows("B", "validation", f"cdebt_{policy}", rep, schedule))
    return ratings


def synthetic_model(directory):
    """Emit the WP10 report format with planted policy outcomes."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    profiles = [("Q-feature", .5, .15), ("Q-maint", .15, .4)]
    profiles.extend((f"grid-{q1:02}-{q2:02}", q1 / 100, q2 / 100)
                    for q1, q2 in product(range(10, 61, 10), (5, 10, 15, 20)))
    trajectories, policies, grid = [], [], []
    def expected(policy, release):
        if policy == "P0":
            return 307 * release
        return 200 + (210 + 10 * (4 - int(policy[1]))) * release

    for profile, q1, q2 in profiles:
        if profile.startswith("grid-"):
            grid.append(dict(profile=profile, q0=1 - q1 - 2 * q2, q1=q1, q2=q2, q3=q2,
                             winner="P4" if q1 > .2 else "", lowest_expected_policy="P4",
                             probability_best=.9 if q1 > .2 else .6,
                             margin_probability=.85 if q1 > .2 else .4))
        for policy in POLICIES:
            policies.append(dict(profile=profile, policy=policy, expected_cum_5=expected(policy, RELEASES),
                                 probability_best=.9 if policy == "P4" else .025,
                                 break_even_release="inf" if policy == "P0" else 3,
                                 expected_breakages=0, expected_security_findings=int(policy == "P0"),
                                 tied_with_lowest=policy in ("P3", "P4"), h_b1_best=policy == "P4"))
            if not profile.startswith("grid-"):
                for release in range(1, RELEASES + 1):
                    cost = expected(policy, release)
                    trajectories.append(dict(profile=profile, policy=policy, release=release,
                                             expected_cum=cost, predictive_low=cost * .9,
                                             predictive_high=cost * 1.1))
    validation = []
    observed_cost = {
        "P0": lambda release: 307 * release,
        "P4": lambda release: 237 * release + (30 if release < 3 else 60),
    }
    for policy, release in product(("P0", "P4"), range(1, RELEASES + 1)):
        observed = observed_cost[policy](release)
        predicted = observed * 1.01
        sign = 1 if observed_cost["P4"](release) > observed_cost["P0"](release) else -1
        validation.append(dict(policy=policy, release=release, predicted=predicted, observed=observed,
                               observed_minus_predicted=observed - predicted, relative_error=.01,
                               relative_error_low=-.03, relative_error_high=.05, h_b5="supported",
                               predicted_p4_minus_p0_sign=sign, observed_p4_minus_p0_sign=sign))
    by_template = {template: item for item, templates in touch_templates().items() for template in templates}
    parameters = []
    for cr in range(1, 11):
        template = f"B{cr:02}"
        item = by_template.get(template, "")
        excess = {"D1": 80, "D2": 40}.get(item, 0)
        row = dict(template=template, item=item, base=103.5, excess=excess,
                   base_low=102, base_high=105, excess_low=excess - 2, excess_high=excess + 2)
        for key, value in (("initial", 30), ("late", 60), ("principal_ratio", 2),
                           ("success", 1), ("breakage", 1 / 18 if item == "D1" else 0)):
            row.update({name: value if item else "" for name in (key, f"{key}_low", f"{key}_high")})
        opportunities = 6 * sum(label == item for label in by_template.values())
        row.update(events=int(item == "D1") if item else "", clean_events=0 if item else "",
                   opportunities=opportunities if item else "", clean_opportunities=opportunities if item else "")
        parameters.append(row)
    for name, rows in (("figure_b1", trajectories), ("figure_b2", grid), ("table_b1", parameters),
                       ("table_b2", policies), ("table_b3", validation)):
        write_csv(directory / f"{name}.csv", rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    ratings = synthetic_logs(args.directory / "results")
    synthetic_model(args.directory / "model")
    (args.directory / "ratings.json").write_text(json.dumps(ratings, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

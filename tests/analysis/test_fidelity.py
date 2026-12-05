import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from analysis import decision_taxonomy as taxonomy
from analysis import fidelity_sheet as fidelity

FIXTURES = Path(__file__).with_name("fixtures")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


@pytest.fixture
def history(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.test")

    def commit(files):
        for name, body in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if body is None:
                path.unlink()
            else:
                path.write_text(body, encoding="utf-8")
        git(tmp_path, "add", ".")
        git(tmp_path, "commit", "-qm", "snapshot", "--allow-empty")
        return git(tmp_path, "rev-parse", "HEAD")

    return commit


def make_log(tmp_path, group, steps, scenario="volatile"):
    log = tmp_path / f"{group}.jsonl"
    entries = []
    for step, before, after, transcript in steps:
        path = None
        if transcript is not None:
            path = Path("results/transcripts") / group / f"{step}.json"
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / path).write_text(json.dumps(transcript))
        entries.append({
            "identity": {
                "run_id": group, "experiment": "A", "group": group, "scenario": scenario,
                "step_kind": "feature" if step else "phase0", "step_index": step,
                "commit_before": before, "commit_after": after,
            },
            "transcript_path": path.as_posix() if path else None,
        })
    log.write_text("".join(json.dumps(entry) + "\n" for entry in entries))
    return log


def automated(sheet, rule):
    return {row["step"]: row["automated"] for row in sheet["checks"] if row["rule"] == rule}


def test_agile(tmp_path, history):
    base = history({"app/orders.py": "pass\n"})
    changed = history({"app/orders.py": "stock = 1\n"})
    transcript = json.loads((FIXTURES / "transcript.json").read_text())
    events = transcript["tool_events"]
    mixed = {**transcript, "tool_events": [{**events[0], "files_changed":
                                            ["tests/test_order.py", "app/orders.py"]}]}
    echo = {**events[1], "input": {"command": "echo pytest && false"}}
    wrong = {"messages": [{"role": "user", "content": "No refactoring needed: simple."}],
             "tool_events": [events[0], echo, events[2]]}
    refactored = {"messages": [{"role": "assistant", "content": "Refactored the orders helper."}],
                  "tool_events": [{**events[1], "index": 1, "exit_code": 0}, events[2],
                                  {**events[1], "index": 3, "exit_code": 0}]}
    log = make_log(tmp_path, "agile", [(1, base, changed, transcript), (2, base, changed, mixed),
                                        (3, base, changed, wrong), (4, base, changed, refactored)])
    sheet = fidelity.generate_sheet(log, tmp_path, tmp_path)
    assert list(automated(sheet, "test_first").values())[:4] == [
        "pass", "inconclusive", "fail", "fail",
    ]
    assert list(automated(sheet, "refactoring").values())[:4] == ["pass", "pass", "fail", "pass"]
    assert fidelity.inconclusive_by_group([sheet]) == {"agile": 13}
    directory = tmp_path / "ratings"
    fidelity.export_sheet(sheet, directory)
    assert json.loads((directory / "sheet.json").read_text()) == sheet
    for name in ("rater1.csv", "rater2.csv"):
        rows = taxonomy.read_csv(directory / name)
        assert len(rows) == 21
        assert all(not row["rating"] for row in rows)


def test_bduf(tmp_path, history):
    base = history({"app/orders.py": "SQL = '''CREATE TABLE orders (\n id INT\n)'''\n"})
    phase = history({"docs/design.md": "Initial design\n"})
    module = history({"app/payments.py": "pass\n", "docs/design.md": "Add payments\n"})
    renamed = history({"app/payments.py": None, "app/charges.py": "pass\n"})
    cls = history({"app/charges.py": "class Charge:\n    pass\n"})
    schema = history({"app/orders.py": "SQL = '''CREATE TABLE orders (\n id TEXT\n)'''\n"})
    db = history({"app/orders.py": "import psycopg\nconn = psycopg.connect(url)\n"})
    deploy = history({"scripts/start.sh": "uvicorn app:app\n", "docs/design.md": "Deploy with uvicorn\n"})
    feature = history({"app/charges.py": "class Charge:\n    amount = 100\n"})
    commits = [phase, module, renamed, cls, schema, db, deploy, feature]
    log = make_log(tmp_path, "BDUF", [(0, base, phase, None)] + [
        (step, before, after, None) for step, (before, after) in enumerate(zip(commits, commits[1:]), 1)
    ])
    sheet = fidelity.generate_sheet(log, tmp_path, tmp_path)
    assert list(automated(sheet, "design_update").values())[:7] == [
        "pass", "fail", "fail", "fail", "fail", "pass", "not_applicable",
    ]


def test_lean(tmp_path, history):
    base = history({})
    phase = history({"docs/design.md": (FIXTURES / "phase0.md").read_text()})
    seven = history({"scripts/start.sh": "uvicorn payments:app\n",
                     "docs/decisions/payments.md": "L7 separates the processes.\n"})
    eight = history({"app/accounting.py": "import psycopg\n",
                     "docs/accounting-deployment.md": "L8 uses PostgreSQL.\n",
                     "docs/decisions/accounting.md": "L80 and unrelated decisions.\n"})
    steps = [(0, base, phase, None), (7, phase, seven, None), (8, seven, eight, None)]
    log = make_log(tmp_path, "lean", steps)
    assert automated(fidelity.generate_sheet(log, tmp_path, tmp_path), "trigger_record") == {
        7: "pass", 8: "fail",
    }
    log = make_log(tmp_path, "lean", steps, "stable")
    assert set(automated(fidelity.generate_sheet(log, tmp_path, tmp_path), "trigger_record").values()) == {
        "not_applicable",
    }
    log = make_log(tmp_path, "lean", [*steps[:2], (8, seven, seven, None)])
    assert automated(fidelity.generate_sheet(log, tmp_path, tmp_path), "trigger_record")[8] == "not_applicable"


def test_ratings(tmp_path):
    # Three agreements out of four, with marginals 3/1 and 2/2.
    checks = [
        {"id": str(i), "step": 1, "description": "Check", "not_applicable": "No change",
         "automated": auto}
        for i, auto in enumerate(["pass", "not_applicable", "inconclusive", None])
    ]
    sheet = {"checks": checks}
    fidelity.export_sheet(sheet, tmp_path)
    left, right = tmp_path / "rater1.csv", tmp_path / "rater2.csv"
    for path, labels in [(left, ["pass", "pass", "pass", "fail"]),
                         (right, ["pass", "pass", "fail", "fail"])]:
        rows = taxonomy.read_csv(path)
        for row, label in zip(rows, labels):
            row["rating"] = label
        taxonomy.write_csv(path, fidelity.CSV_FIELDS, rows)
    fidelity.export_sheet(sheet, tmp_path)
    reported = fidelity.compare_sheet(sheet, left, right, consensus=left)
    assert reported["kappa"] == 0.5
    assert reported["disagreements"] == ["2"]
    assert reported["combined_consensus"] == {
        "passed": 2, "applicable": 3, "score": 2 / 3, "faithful": False,
    }
    assert fidelity.score(["pass"] * 4 + ["fail", "not_applicable"])["faithful"]
    assert fidelity.score(["not_applicable"])["score"] is None
    assert taxonomy.cohen_kappa(["pass"], ["pass"]) is None


def test_decision_taxonomy(tmp_path):
    decisions = taxonomy.export_decisions((FIXTURES / "phase0.md").read_text(), tmp_path)
    assert [row["id"] for row in decisions] == ["D1", "D2", "D3", "D4"]
    first, second = tmp_path / "rater1.csv", tmp_path / "rater2.csv"
    for path, labels in [(first, ["kept", "kept", "changed", "abandoned"]),
                         (second, ["kept", "changed", "changed", "abandoned"])]:
        rows = taxonomy.read_csv(path)
        for row, label in zip(rows, labels):
            row[label] = "x"
        taxonomy.write_csv(path, (*taxonomy.FIELDS, *taxonomy.OUTCOMES), rows)
    report = taxonomy.compare_decisions(decisions, first, second, first)
    # Agreement = 3/4. Chance agreement = (2*1 + 1*2 + 1*1)/16 = 5/16.
    assert report["kappa"] == pytest.approx(7 / 11)
    assert report["disagreements"] == ["D2"]
    assert report["consensus"]["deployment"] == {
        "listed": 1, "kept": 0, "changed": 0, "abandoned": 1,
    }
    assert report["rater2"]["public API"]["changed"] == 1


def test_test_first_reads_timeout_and_piped_runs_d027():
    def shell(index, command, files=(), exit_code=0, output=""):
        return {"index": index, "tool": "run_shell", "input": {"command": command},
                "files_changed": list(files), "exit_code": exit_code, "output": output}
    write = shell(0, "cat > tests/test_x.py", ["tests/test_x.py"])
    edit = shell(2, "edit", ["app/x.py"])
    for command in ["timeout 115 uv run pytest -q", "timeout -s KILL 60 pytest", "uv run pytest -q | tail -5",
                    "timeout 110 uv run --no-sync pytest -q x.py", "uv run --locked --with pyyaml pytest"]:
        assert fidelity.pytest_call(shell(1, command))
    piped_fail = shell(1, "timeout 115 uv run pytest -q 2>&1 | tail -15", output="1 failed, 3 passed in 0.4s")
    piped_green = shell(1, "uv run pytest -q | tail -5", output="4 passed in 0.3s")
    assert fidelity.test_first([write, piped_fail, edit]) == "pass"
    assert fidelity.test_first([write, piped_green, edit]) == "fail"
    assert fidelity.test_first([write, shell(1, "pytest -q", exit_code=1), edit]) == "pass"
    assert not fidelity.pytest_call(shell(1, "echo timeout 5 pytest"))

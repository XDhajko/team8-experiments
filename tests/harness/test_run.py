"""WP11 without Docker: a git-backed local sandbox and a scripted evaluate() drive run.py through baseline,
phase 0, feedback, infrastructure restarts, the spend guard and resume. Every log line is schema-validated
on write, so these tests also check the log contract."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.agent_loop import InfraError
from harness.evaluate import CRResult, EvalResult
from harness.ledger import SpendPaused, spend_add, spend_total
from harness.mock_client import MockClient, tool_use, turn
from harness.run import Run, RunBlocked, RunConfig, cr_message, feedback_message, load_cr
from harness.sandbox import ExecResult

APP = '''def get_order(db, i):
    return db.execute("SELECT * FROM orders JOIN products ON 1=1 WHERE id = ?", (i,))
'''


def _git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()


class GitSandbox:
    def __init__(self, workdir, name="x", image_digest="sha256:test"):
        self.workdir, self.image_digest, self.destroyed = Path(workdir), image_digest, 0

    @classmethod
    def create(cls, run_id, codebase, workdir):
        workdir.mkdir(parents=True)
        (workdir / "app").mkdir()
        (workdir / "app/orders.py").write_text(APP)
        _git(workdir, "init", "-q", "-b", "main")
        _git(workdir, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init")
        sb = cls(workdir)
        sb.commit("Initial snapshot")
        return sb

    def exec(self, cmd, timeout_s=120):
        r = subprocess.run(["bash", "-c", cmd], cwd=self.workdir, capture_output=True, text=True)
        return ExecResult(r.returncode, r.stdout, r.stderr, False)

    def commit(self, message):
        _git(self.workdir, "add", "--all")
        _git(self.workdir, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message)
        return _git(self.workdir, "rev-parse", "HEAD")

    def reset_to(self, sha):
        _git(self.workdir, "reset", "-q", "--hard", sha)
        _git(self.workdir, "clean", "-qffdx")

    def destroy(self):
        self.destroyed += 1


class ScriptedEval:
    """fails(call_no, crs) -> set of CR ids that fail on this evaluation."""

    def __init__(self, fails=lambda n, crs: set()):
        self.fails, self.calls = fails, []

    def __call__(self, workdir, sha, crs, exp, services, security_check=False):
        self.calls.append(list(crs))
        bad = self.fails(len(self.calls), crs)
        per = {c: CRResult(c not in bad, [f"/hidden/tests/a/test_{c}.py::test_x"] if c in bad else []) for c in crs}
        return EvalResult(per, 0.5, False, None if exp == "A" else False)


def row(steps=("A01", "A02"), phase0=None, condition="agile"):
    return {"run_id": "t-A-volatile-agile-r1", "experiment": "A", "group": "agile", "scenario": "volatile", "rep": 1,
            "codebase": "a_skeleton", "condition": condition, "phase0": phase0, "steps": list(steps), "seed": 1}


def cfg(tmp_path, client, ev=None, limit=90.0):
    return RunConfig(root=tmp_path, spend_limit=limit,
                     client=client, sandbox_factory=GitSandbox.create, sandbox_attach=GitSandbox,
                     evaluate=ev or ScriptedEval())


def lines(c, r):
    return [json.loads(l) for l in (c.root / "results" / f"{r['run_id']}.jsonl").read_text().splitlines()]


def done():
    return turn({"type": "text", "text": "Done."})


def test_full_run_logs_baseline_phase0_and_steps(tmp_path):
    client = MockClient([turn(tool_use("write_file", {"path": "docs/design.md", "content": "# d\n"})), done(),
                         turn(tool_use("write_file", {"path": "app/discount.py", "content": "X = 1\n"})), done(),
                         done()])
    r = row(phase0="phase0_bduf", condition="bduf")
    c = cfg(tmp_path, client)
    assert Run(r, c).execute() == "complete"
    ls = lines(c, r)
    assert [(l["identity"]["step_kind"], l["identity"]["step_index"]) for l in ls] == \
        [("baseline", 0), ("phase0", 0), ("feature", 1), ("feature", 2)]
    assert ls[0]["structure"]["sql_function_count"] == 1 and ls[0]["usage"] is None
    assert ls[1]["diff"]["docs_lines_added"] == 1 and ls[1]["outcome"]["cr_passed"] is None
    assert ls[2]["diff"]["files_changed"] == 1 and ls[2]["outcome"]["cr_passed"] is True
    assert ls[3]["outcome"]["delivered_so_far"] == 2 and ls[3]["outcome"]["earlier_total"] == 1
    assert ls[3]["identity"]["commit_before"] == ls[2]["identity"]["commit_after"]
    assert c.evaluate.calls == [["A01"], ["A02", "A01"]]  # current CR first, then earlier ones
    assert abs(spend_total(c.spend_file) - sum(l["usage"]["usd"] for l in ls[1:])) < 1e-5  # log rounds to 6 decimals
    t = json.loads((c.root / ls[2]["transcript_path"]).read_text())
    assert t["passed_crs"] == ["A01"] and t["user"].startswith("# Change request: ")
    assert (c.root / "results/state" / r["run_id"] / "COMPLETE").exists()


def test_feedback_names_only_then_exhausted(tmp_path):
    client = MockClient([done(), done(), done()])
    c = cfg(tmp_path, client, ScriptedEval(lambda n, crs: {"A01"}))
    Run(row(steps=["A01"]), c).execute()
    out = lines(c, row())[1]["outcome"]
    assert out["stop_reason"] == "feedback_exhausted" and out["feedback_rounds"] == 2 and out["cr_passed"] is False
    sent = [m["content"] for m in client.requests[-1]["messages"] if m["role"] == "user"]
    assert sent[1] == "These acceptance tests fail:\n- test_A01.py::test_x"  # no /hidden path
    assert len(client.requests) == 3


def test_feedback_fixes_and_regressions_are_counted(tmp_path):
    # A01 passes at step 1; at step 2 A01 regresses on first evaluation, is fixed after one feedback round
    ev = ScriptedEval(lambda n, crs: {"A01"} if n == 2 else set())
    c = cfg(tmp_path, MockClient([done(), done(), done()]), ev)
    Run(row(), c).execute()
    out = lines(c, row())[2]["outcome"]
    assert out["stop_reason"] == "done" and out["feedback_rounds"] == 1 and out["regressions"] == 0
    ev2 = ScriptedEval(lambda n, crs: {"A01"} if n >= 2 else set())
    c2 = cfg(tmp_path / "b", MockClient([done()] * 5), ev2)
    Run(row(), c2).execute()
    assert lines(c2, row())[2]["outcome"]["regressions"] == 1


def test_earlier_failed_cr_does_not_trigger_feedback(tmp_path):
    ev = ScriptedEval(lambda n, crs: {"A01"})  # A01 never passes
    c = cfg(tmp_path, MockClient([done()] * 4), ev)
    Run(row(), c).execute()
    step2 = lines(c, row())[2]["outcome"]
    assert step2["feedback_rounds"] == 0 and step2["cr_passed"] is True and step2["regressions"] == 0


def test_no_feedback_after_a_cap(tmp_path):
    client = MockClient([turn(tool_use("list_dir", {}), usage={"input_tokens": 10, "output_tokens": 30_000})])
    c = cfg(tmp_path, client, ScriptedEval(lambda n, crs: {"A01"}))
    Run(row(steps=["A01"]), c).execute()
    out = lines(c, row())[1]["outcome"]
    assert out["stop_reason"] == "output_cap" and out["feedback_rounds"] == 0


def _failing_messages(client, fail_times):
    real = client.messages.stream
    state = {"n": 0}

    def stream(**kw):
        state["n"] += 1
        if state["n"] in fail_times:
            client.requests.append(kw)
            raise InfraError("HTTP 529")
        return real(**kw)
    client.messages.stream = stream


def test_infra_error_restarts_once_and_keeps_tokens(tmp_path):
    client = MockClient([turn(tool_use("write_file", {"path": "junk.txt", "content": "x"})), done()])
    _failing_messages(client, {2})  # first attempt writes junk, then the API fails
    c = cfg(tmp_path, client)
    Run(row(steps=["A01"]), c).execute()
    l = lines(c, row())[1]
    assert l["outcome"]["infra_restarts"] == 1 and l["outcome"]["stop_reason"] == "done"
    assert l["usage"]["infra_attempt_tokens"] == 5_800 and l["usage"]["requests"] == 2
    assert not (c.root / "results/workspaces" / row()["run_id"] / "junk.txt").exists()  # restored from the snapshot


def test_second_infra_error_blocks_then_resume_completes(tmp_path):
    client = MockClient([done(), done()])
    _failing_messages(client, {1, 2})
    c = cfg(tmp_path, client)
    with pytest.raises(RunBlocked):
        Run(row(steps=["A01"]), c).execute()
    assert (c.root / "results/state" / row()["run_id"] / "pending/01-A01.json").exists()
    assert Run(row(steps=["A01"]), c).execute() == "complete"
    l = lines(c, row())
    assert len(l) == 2 and l[1]["outcome"]["infra_restarts"] == 2


def test_spend_guard_pauses_before_next_step_and_resume_continues(tmp_path):
    c = cfg(tmp_path, MockClient([done(), done()]), limit=0.001)
    spend_add(c.spend_file, "other", "x", 0.0009)
    with pytest.raises(SpendPaused):
        Run(row(), c).execute()  # step 1 runs (below limit), step 2 is not started
    assert len(lines(c, row())) == 2
    c.spend_limit = 90
    assert Run(row(), c).execute() == "complete"
    l = lines(c, row())
    assert [x["identity"]["step_index"] for x in l] == [0, 1, 2]
    assert l[2]["identity"]["commit_before"] == l[1]["identity"]["commit_after"]


def test_cr_message_hides_id_and_feedback_variants():
    assert load_cr("R-D1")["id"] == "R-D1"
    msg = cr_message(load_cr("A05v"))
    assert "A05v" not in msg and msg.startswith("# Change request: ") and "## Interface" in msg
    assert "10 minutes" in feedback_message([], True) and "/health" in feedback_message([], False)

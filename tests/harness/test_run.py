"""WP11 without Docker: a git-backed local sandbox and a scripted evaluate() drive run.py through baseline,
phase 0, feedback, infrastructure restarts, the spend guard and resume. Every log line is schema-validated
on write, so these tests also check the log contract."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import anthropic
import httpx2
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.agent_loop import InfraError
from harness.evaluate import CRResult, EvalResult
from harness.ledger import SpendPaused, spend_add, spend_total
from harness.mock_client import MockClient, tool_use, turn
from harness.run import Run, RunBlocked, RunConfig, cr_message, feedback_message, load_cr
from harness.sandbox import ExecResult

ROOT_CRS = Path(__file__).resolve().parents[2] / "crs"

APP = '''def get_order(db, i):
    return db.execute("SELECT * FROM orders JOIN products ON 1=1 WHERE id = ?", (i,))
'''


def _git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()


class GitSandbox:
    def __init__(self, workdir, name="x", image_digest="sha256:test"):
        self.workdir, self.image_digest, self.destroyed, self.services = Path(workdir), image_digest, 0, []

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

    def use_services(self, services):
        self.services.append(set(services))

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
    assert t["passed_crs"] == ["A01"] and t["user"].startswith(load_cr("A01")["text"].strip()[:40])
    assert ls[1]["outcome"]["phase0_code_change"] is False and ls[2]["outcome"]["phase0_code_change"] is None
    assert (c.root / "results/state" / r["run_id"] / "COMPLETE").exists()


def test_feedback_names_only_then_exhausted(tmp_path):
    client = MockClient([done(), done(), done()])
    c = cfg(tmp_path, client, ScriptedEval(lambda n, crs: {"A01"}))
    Run(row(steps=["A01"]), c).execute()
    out = lines(c, row())[1]["outcome"]
    assert out["stop_reason"] == "feedback_exhausted" and out["feedback_rounds"] == 2 and out["cr_passed"] is False
    sent = [m["content"] for m in client.requests[-1]["messages"] if m["role"] == "user"]
    assert sent[1] == "These acceptance tests fail:\n- test_x"  # function name only: no path, file or CR id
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
    client = MockClient([turn(tool_use("list_dir", {}), usage={"input_tokens": 10, "output_tokens": 60_000})])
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
    cr = load_cr("A05v")
    msg = cr_message(cr)
    assert "A05v" not in msg and cr["title"] not in msg and msg.startswith(cr["text"].strip()) and "## Interface" in msg
    assert "10 minutes" in feedback_message([], True) and "/health" in feedback_message([], False)


def _api_error(cls, status, message, body_type):
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    body = {"type": "error", "error": {"type": body_type, "message": message}}
    return cls(message, response=httpx2.Response(status, request=req, json=body), body=body)


BILLING = [
    _api_error(anthropic.PaymentRequiredError, 402, "billing problem", "billing_error"),
    _api_error(anthropic.BadRequestError, 400, "Your credit balance is too low to access the Anthropic API.",
               "invalid_request_error"),
    _api_error(anthropic.EnforcedSpendLimitReachedError, 429, "spend limit reached", "rate_limit_error"),
]


@pytest.mark.parametrize("err", BILLING, ids=["402", "400-credit", "429-spend-cap"])
def test_billing_error_pauses_everything_and_is_never_a_failure(tmp_path, err):
    client = MockClient([done(), done(), done()])
    real = client.messages.stream
    calls = {"n": 0}

    def stream(**kw):
        calls["n"] += 1
        if calls["n"] == 2:  # first request of step 2
            client.requests.append(kw)
            raise err
        return real(**kw)
    client.messages.stream = stream
    c = cfg(tmp_path, client)
    with pytest.raises(SpendPaused):
        Run(row(), c).execute()
    ls = lines(c, row())
    assert [l["identity"]["step_index"] for l in ls] == [0, 1]  # no infra_error line, no failed CR logged
    assert (c.root / "results/state/PAUSED").exists()
    # every other run stops before its next step, without sending anything
    other = dict(row(), run_id="t-A-volatile-lean-r1", group="lean", condition="lean")
    n = len(client.requests)
    with pytest.raises(SpendPaused):
        Run(other, c).execute()
    assert len(client.requests) == n
    # after a top-up the step reruns from its snapshot; the paused attempt's tokens are not flagged as infra
    (c.root / "results/state/PAUSED").unlink()
    assert Run(row(), c).execute() == "complete"
    step2 = lines(c, row())[2]
    assert step2["outcome"]["stop_reason"] == "done" and step2["outcome"]["infra_restarts"] == 0
    assert step2["usage"]["infra_attempt_tokens"] == 0


FORBIDDEN_ROW = {"run_id": "t-A-volatile-lean-r1", "experiment": "A", "group": "lean", "scenario": "volatile",
                 "rep": 1, "codebase": "a_skeleton", "condition": "lean", "phase0": None, "steps": ["A01", "A05v"],
                 "seed": 1}


def _leaks(text: str, r: dict) -> list[str]:
    import re
    tokens = {r["run_id"], r["group"], r["scenario"], *r["steps"], "A05", "pilot"}
    return [t for t in tokens if re.search(rf"(?<![A-Za-z0-9]){re.escape(t)}(?![A-Za-z0-9])", text, re.I)]


def test_agent_visible_metadata_is_neutral(tmp_path):
    ev = ScriptedEval(lambda n, crs: {"A05v"} if n == 2 else set())
    c = cfg(tmp_path, MockClient([done()] * 4), ev)
    Run(FORBIDDEN_ROW, c).execute()
    ws = next((c.root / "results/workspaces").iterdir())
    seen = "\n".join([
        str(ws.relative_to(c.root)),
        _git(ws, "log", "--all", "--format=%an %ae %cn %ce %s %b"),
        _git(ws, "branch", "-a"), _git(ws, "tag"), _git(ws, "reflog", "--format=%gs"),
        (ws / ".git/COMMIT_EDITMSG").read_text(),
        *[m["content"] for m in c.client.requests[-1]["messages"] if isinstance(m["content"], str)],
    ])
    assert _leaks(seen, FORBIDDEN_ROW) == []
    assert "These acceptance tests fail" in seen  # the feedback message was part of what we checked


def _docker_ready():
    r = subprocess.run(["docker", "image", "inspect", "team8/a_skeleton"], capture_output=True)
    return r.returncode == 0


@pytest.mark.skipif(shutil.which("docker") is None or not _docker_ready(), reason="needs Docker and team8 images")
def test_nothing_identifying_inside_the_agent_container(tmp_path):
    from harness.sandbox import Sandbox
    probe = ("hostname; cat /etc/hostname /etc/hosts; env; cat /proc/self/mountinfo /proc/1/cmdline; pwd; "
             "git log --all --format='%an %ae %s'; git branch -a; ls -la /workspace /tmp")
    client = MockClient([turn(tool_use("run_shell", {"command": probe})), done()])
    c = cfg(tmp_path, client)
    c.sandbox_factory, c.sandbox_attach = Sandbox.create, Sandbox
    Run(dict(FORBIDDEN_ROW, steps=["A01"]), c).execute()
    out = json.loads((c.root / "results/transcripts" / FORBIDDEN_ROW["run_id"] / "1.json").read_text())
    seen = out["tool_events"][0]["output"]
    assert "workspace" in seen  # the probe ran
    assert _leaks(seen, FORBIDDEN_ROW) == [], seen


def test_services_start_at_the_first_cr_that_requires_them(tmp_path):
    run = Run(row(steps=["A07v", "A08v", "A09v"]), cfg(tmp_path, MockClient([done()] * 3)))
    run.execute()
    assert run.sandbox.services == [set(), {"postgres"}, {"postgres"}]  # D-015: A08v requires PostgreSQL


@pytest.mark.skipif(shutil.which("docker") is None or not _docker_ready(), reason="needs Docker and team8 images")
def test_agent_postgres_is_reachable_internal_and_cleaned_up(tmp_path):
    from harness.sandbox import Sandbox, _docker
    sb = Sandbox.create("x", "a_skeleton", tmp_path / "ws")
    try:
        assert sb.exec("command -v python").stdout.strip() == "/opt/team8/bin/python"  # login shell keeps the venv
        sb.use_services({"postgres"})
        query = ("python -c \"import os, psycopg; c = psycopg.connect(os.environ['ACCOUNTING_DATABASE_URL']); "
                 "c.execute('CREATE TABLE t (x int)'); c.commit(); "
                 "print(c.execute('SELECT count(*) FROM pg_tables WHERE tablename = %s', ['t']).fetchone()[0])\"")
        assert sb.exec(query).stdout.strip() == "1"
        internet = sb.exec("python -c \"import socket; socket.create_connection(('1.1.1.1', 443), timeout=3)\"")
        assert internet.exit_code != 0  # internal network: no route out
        sb.reset_to(sb.commit("step 1"))  # an infra restart empties the database, as it cleans the workspace
        assert sb.exec(query).stdout.strip() == "1"
    finally:
        sb.destroy()
    left = _docker("ps", "-a", "--filter", f"name={sb._name}", "-q").stdout + \
        _docker("network", "ls", "--filter", f"name={sb._name}", "-q").stdout
    assert left.strip() == ""


@pytest.mark.skipif(shutil.which("docker") is None or not _docker_ready(), reason="needs Docker and team8 images")
def test_agent_commands_that_kill_processes_are_failed_commands_not_infra(tmp_path):
    from harness.sandbox import Sandbox
    sb = Sandbox.create("x", "a_skeleton", tmp_path / "ws")  # D-019
    try:
        r = sb.exec("kill -TERM $PPID; kill -INT $PPID; kill -HUP $PPID; sleep 1; echo alive")
        assert r.exit_code == 0 and "alive" in r.stdout, r  # catchable signals: the supervisor survives
        r = sb.exec("kill -KILL $PPID; sleep 5")
        assert r.exit_code == 137 and "stopped together" in r.stderr, r  # a failed command, no exception
        assert sb.exec("echo still").stdout.strip() == "still"
        # killing the container's own process stops the container: restarted on the same workspace
        r = sb.exec("for p in /proc/[0-9]*; do grep -qa '^sleep' $p/cmdline 2>/dev/null && kill -KILL ${p#/proc/}; "
                    "done; sleep 10")
        assert r.exit_code >= 128, r
        assert sb.exec("echo back; test -d /workspace/app && echo files").stdout.split() == ["back", "files"]
    finally:
        sb.destroy()


@pytest.mark.skipif(shutil.which("docker") is None or not _docker_ready(), reason="needs Docker and team8 images")
def test_uv_lock_works_offline_after_a_dependency_change(tmp_path):
    from harness.sandbox import Sandbox
    sb = Sandbox.create("x", "b_cdebt", tmp_path / "ws")  # D-016: the image's uv cache, no network
    try:
        r = sb.exec("sed -i 's/paylib==1.0.0/paylib==2.0.0/; s/paylib-1.0.0-py3/paylib-2.0.0-py3/' pyproject.toml"
                    " && uv lock && grep -A1 'name = \"paylib\"' uv.lock")
        assert r.exit_code == 0 and 'version = "2.0.0"' in r.stdout, r
    finally:
        sb.destroy()


def test_security_check_source_is_logged(tmp_path, monkeypatch):
    import harness.run as run_mod
    monkeypatch.setattr(run_mod.run_all, "b_block", lambda w: {"debt_status": dict.fromkeys(("D1", "D2", "D3"), "resolved")})
    r = dict(row(steps=["B01"]), run_id="t-B-calibration-c0-r1", experiment="B", group="c0", scenario="calibration",
             codebase="b_c0", condition=None)
    c = cfg(tmp_path, MockClient([done()]))
    Run(r, c).execute()
    ls = lines(c, r)
    assert [l["b"]["security_check_source"] for l in ls] == ["fallback", "probe"]


def test_api_key_parsing_never_touches_environment(tmp_path, monkeypatch):
    import os
    from harness.orchestrate import api_key
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    f = tmp_path / ".env"
    f.write_text("# key\nexport ANTHROPIC_API_KEY='sk-ant-test'\n")
    assert api_key(f) == "sk-ant-test" and "ANTHROPIC_API_KEY" not in os.environ


def test_phase0_code_change_is_flagged(tmp_path):
    client = MockClient([turn(tool_use("write_file", {"path": "app/x.py", "content": "X = 1\n"})), done(), done()])
    r = row(steps=["A01"], phase0="phase0_lean", condition="lean")
    c = cfg(tmp_path, client)
    Run(r, c).execute()
    assert lines(c, r)[1]["outcome"]["phase0_code_change"] is True


def test_no_cr_message_identifies_its_cr():
    import re
    paths = sorted((ROOT_CRS).glob("*/*.yaml"))
    ids = [p.stem for p in paths]
    words = ["bduf", "agile", "lean", "c0", "d1only", "d2only", "d3only", "cdebt", "volatile", "stable",
             "calibration", "initial_principal", "validation", "pilot", "D1", "D2", "D3", "debt", "repay", "repayment"]
    for p in paths:
        cr = load_cr(p.stem)
        msg = cr_message(cr)
        assert cr["title"] not in msg, p.stem
        hits = [t for t in ids + words if re.search(rf"(?<![A-Za-z0-9]){re.escape(t)}(?![A-Za-z0-9])", msg, re.I)]
        assert hits == [], (p.stem, hits)

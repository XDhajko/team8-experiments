"""WP1 done-when (mock part): every cap and stop reason triggers, the ledger equals summed usage,
requests carry exactly the protocol's settings, and file tools cannot leave the workspace."""
import subprocess
import sys
from pathlib import Path

import anthropic
import httpx2
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.agent_loop import MODEL, Caps, InfraError, Session
from harness.mock_client import MockClient, tool_use, turn
from harness.sandbox import ExecResult
from harness.tools import TOOLS, Tools


class LocalSandbox:
    """Runs commands on the host in a temp dir; stands in for the Docker sandbox in unit tests."""

    def __init__(self, workdir: Path):
        self.workdir = workdir

    def exec(self, cmd, timeout_s=120):
        try:
            r = subprocess.run(["bash", "-lc", cmd], cwd=self.workdir, capture_output=True, text=True, timeout=timeout_s)
            return ExecResult(r.returncode, r.stdout, r.stderr, False)
        except subprocess.TimeoutExpired:
            return ExecResult(124, "", "", True)


def session(tmp_path, client, caps=Caps()):
    return Session(client=client, tools=Tools(LocalSandbox(tmp_path)), system="SYSTEM", caps=caps)


def test_done_path_writes_file_and_records_events(tmp_path):
    client = MockClient([
        turn(tool_use("write_file", {"path": "app/x.py", "content": "X = 1\n"})),
        turn(tool_use("run_shell", {"command": "cat app/x.py"})),
        turn({"type": "text", "text": "Done."}),
    ])
    s = session(tmp_path, client)
    assert s.run("CR text") == "done"
    assert (tmp_path / "app/x.py").read_text() == "X = 1\n"
    assert [e["files_changed"] for e in s.tool_events] == [["app/x.py"], []]
    assert s.tool_events[1]["exit_code"] == 0 and "X = 1" in s.tool_events[1]["output"]
    assert s.tool_calls == 2 and s.ledger.requests == 3


def test_ledger_equals_summed_usage(tmp_path):
    usages = [{"input_tokens": 1200, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 700, "output_tokens": 450},
              {"input_tokens": 300, "cache_read_input_tokens": 10500, "cache_creation_input_tokens": 0, "output_tokens": 90}]
    client = MockClient([turn(tool_use("list_dir", {}), usage=usages[0]), turn({"type": "text", "text": "ok"}, usage=usages[1])])
    s = session(tmp_path, client)
    s.run("CR")
    assert s.ledger.total == sum(sum(u.values()) for u in usages)
    assert s.ledger.output == 540 and s.ledger.cache_read == 19500
    usd = (1500 * 0.10 + 700 * 0.125 + 19500 * 0.01 + 540 * 0.50) / 1e6
    assert abs(s.ledger.usd - usd) < 1e-12
    log = s.ledger.as_log(s.tool_calls)
    assert log["total_tokens"] == s.ledger.total and len(log["per_request"]) == 2


def test_request_settings_are_the_protocols(tmp_path):
    client = MockClient([turn({"type": "text", "text": "ok"})])
    session(tmp_path, client).run("CR")
    kw = client.requests[0]
    assert kw["model"] == MODEL == "claude-haiku-5-5"
    assert kw["thinking"] == {"type": "adaptive"} and kw["output_config"] == {"effort": "medium"}
    assert kw["cache_control"] == {"type": "ephemeral"} and kw["tools"] is TOOLS
    assert not {"temperature", "top_p", "top_k"} & kw.keys()
    assert client.count_calls[0]["model"] == kw["model"]


def test_tool_result_clearing_is_server_side_d017(tmp_path):
    client = MockClient([turn(tool_use("run_shell", {"command": f"echo {i}"}, id=f"t{i}"), cleared=c)
                         for i, c in enumerate([None, (5, 31_000), (5, 31_000), (9, 45_000)])]
                        + [turn({"type": "text", "text": "Done."}, cleared=(9, 45_000))])
    s = session(tmp_path, client)
    assert s.run("CR") == "done"
    cm = {"edits": [{"type": "clear_tool_uses_20250919", "trigger": {"type": "input_tokens", "value": 60_000},
                     "clear_at_least": {"type": "input_tokens", "value": 30_000},
                     "keep": {"type": "tool_uses", "value": 6}}]}
    for kw in client.requests + client.count_calls:  # the guard counts the prompt as the API will send it
        assert kw["context_management"] == cm and kw["betas"] == ["context-management-2025-06-27"]
    assert s.clearings == 2 and s.tokens_cleared == 45_000  # the same cleared set again is not a new clearing
    assert [e["cleared_tool_uses"] for e in s.transcript()["context_edits"]] == [0, 5, 5, 9, 9]
    # the harness itself never edits what was sent: every tool result is still the tool's output
    results = [b["content"] for m in s.messages if m["role"] == "user" and isinstance(m["content"], list)
               for b in m["content"]]
    assert results == [e["output"] for e in s.tool_events]
    assert s.request_settings()["context_editing"] == \
        "clear_tool_uses_20250919 trigger=60000 clear_at_least=30000 keep=6"


def test_max_tokens_is_remaining_allowance(tmp_path):
    client = MockClient([turn(tool_use("list_dir", {}), usage={"input_tokens": 0, "output_tokens": 59_000}),
                         turn({"type": "text", "text": "ok"})], prompt_tokens=10_000)
    session(tmp_path, client).run("CR")
    assert client.requests[0]["max_tokens"] == 60_000
    assert client.requests[1]["max_tokens"] == 1_000  # output cap binds


def test_context_cap_sends_nothing(tmp_path):
    client = MockClient([turn({"type": "text", "text": "never"})], prompt_tokens=95_001)
    assert session(tmp_path, client).run("CR") == "context_cap"
    assert client.requests == []


def test_token_cap_sends_nothing_once_total_would_cross(tmp_path):
    # usage input equals the counted prompt, as on the real API
    u = {"input_tokens": 92_000, "output_tokens": 2_000}
    client = MockClient([turn(tool_use("list_dir", {}, id=f"t{i}"), usage=u) for i in range(5)], prompt_tokens=92_000)
    s = session(tmp_path, client, caps=Caps(total_tokens=300_000))
    assert s.run("CR") == "token_cap"
    assert len(client.requests) == 3 and s.ledger.total == 282_000
    assert client.requests[2]["max_tokens"] == 300_000 - 188_000 - 92_000  # total cap binds, not output


def test_output_cap_when_allowance_spent(tmp_path):
    client = MockClient([turn(tool_use("list_dir", {}), usage={"input_tokens": 10, "output_tokens": 60_000})])
    s = session(tmp_path, client)
    assert s.run("CR") == "output_cap" and len(client.requests) == 1


def test_max_tokens_stop_never_runs_tools(tmp_path):
    client = MockClient([turn(tool_use("write_file", {"path": "a.txt", "content": "x"}), stop_reason="max_tokens",
                              usage={"input_tokens": 10, "output_tokens": 60_000})])
    s = session(tmp_path, client)
    assert s.run("CR") == "output_cap"
    assert not (tmp_path / "a.txt").exists() and s.tool_calls == 0


def test_tool_cap_after_80_calls(tmp_path):
    client = MockClient([turn(tool_use("list_dir", {}, id=f"t{i}"), usage={"input_tokens": 100, "output_tokens": 10})
                         for i in range(81)], prompt_tokens=1_000)
    s = session(tmp_path, client)
    assert s.run("CR") == "tool_cap"
    assert s.tool_calls == 80


def test_caps_are_d018():
    assert Caps() == Caps(total_tokens=2_000_000, output_tokens=60_000, tool_calls=80, prompt_tokens=95_000, usd=0.08)


def test_cost_cap_no_request_can_cross_eight_cents(tmp_path):
    u = {"input_tokens": 90_000, "output_tokens": 1_000}  # $0.0095 a request
    client = MockClient([turn(tool_use("list_dir", {}, id=f"t{i}"), usage=u) for i in range(20)], prompt_tokens=90_000)
    s = session(tmp_path, client)
    assert s.run("CR") == "cost_cap"
    assert len(client.requests) == 8 and s.ledger.usd <= 0.08
    # the 8th request may only produce what the remaining dollars buy, with its prompt priced as a cache write
    assert 4_499 <= client.requests[7]["max_tokens"] <= 4_500


def test_cost_cap_uses_actual_spend_so_cached_900k_session_runs(tmp_path):
    # 10 requests of 90K, mostly cache reads: actual spend about $0.013. Pricing all 900K at the worst
    # rate would be $0.1125 and stop the session; only the next prompt may be priced pessimistically.
    u = {"input_tokens": 500, "cache_read_input_tokens": 88_000, "cache_creation_input_tokens": 1_000,
         "output_tokens": 500}
    client = MockClient([turn(tool_use("list_dir", {}, id=f"t{i}"), usage=u) for i in range(9)]
                        + [turn({"type": "text", "text": "Done."}, usage=u)], prompt_tokens=89_500)
    s = session(tmp_path, client)
    assert s.run("CR") == "done"
    assert s.ledger.total == 900_000 and s.ledger.usd < 0.014
    assert 900_000 * 0.125e-6 > Caps().usd  # the naive rule would have stopped it
    assert all(r["max_tokens"] > 20_000 for r in client.requests)  # cost never bound max_tokens


def test_feedback_continues_same_session_and_ledger(tmp_path):
    client = MockClient([turn({"type": "text", "text": "first"}), turn({"type": "text", "text": "fixed"})])
    s = session(tmp_path, client)
    s.run("CR")
    before = s.ledger.total
    assert s.run("These acceptance tests fail: test_x") == "done"
    assert s.ledger.requests == 2 and s.ledger.total > before
    assert [m["role"] for m in s.messages] == ["user", "assistant", "user", "assistant"]


def test_api_failure_is_infra_error(tmp_path):
    err = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    with pytest.raises(InfraError):
        session(tmp_path, MockClient(raise_on_request=err)).run("CR")


def test_refusal_ends_as_done_and_is_flagged(tmp_path):
    s = session(tmp_path, MockClient([turn({"type": "text", "text": "no"}, stop_reason="refusal")]))
    assert s.run("CR") == "done" and s.refusal


@pytest.mark.parametrize("path", ["../outside.txt", "/etc/passwd", ".git/config", "link/secret.txt"])
def test_file_tools_cannot_leave_workspace(tmp_path, path):
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("KEY")
    (tmp_path / ".git").mkdir()
    (tmp_path / "link").symlink_to(outside)
    tools = Tools(LocalSandbox(tmp_path))
    for name, inp in [("read_file", {"path": path}), ("write_file", {"path": path, "content": "x"})]:
        content, is_error, _ = tools.run(name, inp)
        assert is_error and "KEY" not in content
    assert (outside / "secret.txt").read_text() == "KEY"


def test_invalid_tool_input_is_an_error_result(tmp_path):
    tools = Tools(LocalSandbox(tmp_path))
    content, is_error, _ = tools.run("write_file", {"path": "a.txt"})
    assert is_error and "content" in content
    assert tools.run("rm_rf", {})[1]


def test_workspace_prefix_paths_are_accepted(tmp_path):
    tools = Tools(LocalSandbox(tmp_path))
    assert not tools.run("write_file", {"path": "/workspace/b.txt", "content": "y"})[1]
    assert (tmp_path / "b.txt").read_text() == "y"

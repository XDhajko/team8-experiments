from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness import sandbox

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def toy_sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(sandbox, "CODEBASES", FIXTURES / "codebases")
    subprocess.run(["docker", "tag", "team8/base", "team8/toy_wp2"], check=True)
    instance = sandbox.Sandbox.create("toy", "toy_wp2", tmp_path / "workspace")
    try:
        yield instance
    finally:
        instance.destroy()


def test_sandbox_visibility_and_network(toy_sandbox):
    result = toy_sandbox.exec(
        r"find / -type d \( -name hidden -o -name crs \) -print 2>/dev/null; "
        "ip_devices=$(ls /sys/class/net); printf '%s\\n' \"$ip_devices\"; "
        "test -z \"${ANTHROPIC_API_KEY+x}\""
    )
    assert result == sandbox.ExecResult(0, "lo\n", "", False)
    assert subprocess.check_output(
        ["docker", "inspect", "-f", "{{.HostConfig.NetworkMode}}", toy_sandbox._name],
        text=True,
    ).strip() == "none"


def test_sandbox_reset_and_timeout(toy_sandbox):
    initial = toy_sandbox.commit("Before edits")
    assert toy_sandbox.exec("echo changed > app.py; touch ignored /tmp/ephemeral").exit_code == 0
    assert toy_sandbox.exec("exit 137") == sandbox.ExecResult(137, "", "", False)
    timed_out = toy_sandbox.exec("echo started; sleep 30", timeout_s=1)
    assert timed_out.timed_out
    assert timed_out.stdout == "started\n"
    toy_sandbox.reset_to(initial)
    assert toy_sandbox.exec(
        "grep -q 'class Handler' app.py && test ! -e ignored && test ! -e /tmp/ephemeral"
    ).exit_code == 0

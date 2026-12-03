"""Scripted stand-in for anthropic.Anthropic (WP1/WP11 --mock): same calls, no network, no cost."""
from __future__ import annotations

import json
import shlex
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS


def tool_use(name: str, tool_input: dict, id: str | None = None) -> dict:
    return {"type": "tool_use", "id": id or f"toolu_{name}_{abs(hash(json.dumps(tool_input, sort_keys=True))) % 10**8}",
            "name": name, "input": tool_input}


def turn(*blocks: dict, stop_reason: str | None = None, usage: dict | None = None,
         cleared: tuple[int, int] | None = None) -> dict:
    """One scripted assistant response. Plain text blocks: {"type": "text", "text": ...}.
    cleared: (tool uses, input tokens) the API's tool-result clearing reports for this request."""
    has_tool = any(b["type"] == "tool_use" for b in blocks)
    return {"content": list(blocks), "stop_reason": stop_reason or ("tool_use" if has_tool else "end_turn"),
            "cleared": cleared,
            "usage": usage or {"input_tokens": 1_000, "cache_read_input_tokens": 4_000,
                               "cache_creation_input_tokens": 500, "output_tokens": 300}}


class _Stream:
    def __init__(self, message):
        self._m = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self._m


class _Messages:
    def __init__(self, owner):
        self.o = owner

    def count_tokens(self, **kw):
        self.o.count_calls.append(kw)
        if self.o.prompt_tokens is not None:
            n = self.o.prompt_tokens(len(self.o.count_calls)) if callable(self.o.prompt_tokens) else self.o.prompt_tokens
        else:
            n = len(json.dumps(kw["messages"], default=str)) // 4 + 2_000
        return NS(input_tokens=n)

    def stream(self, **kw):
        self.o.requests.append(kw)
        if self.o.raise_on_request is not None:
            raise self.o.raise_on_request
        if not self.o.script:
            spec = turn({"type": "text", "text": "Done."})
        else:
            spec = self.o.script.pop(0)
        blocks = [NS(**b) for b in spec["content"]]
        edits = [] if not spec.get("cleared") else [NS(type="clear_tool_uses_20250919", cleared_tool_uses=spec["cleared"][0],
                                                        cleared_input_tokens=spec["cleared"][1])]
        return _Stream(NS(content=blocks, stop_reason=spec["stop_reason"], usage=NS(**spec["usage"]),
                          context_management=NS(applied_edits=edits)))


class MockClient:
    """script: list of turn() dicts, consumed one per request. prompt_tokens: fixed int or f(call_number)."""

    def __init__(self, script=None, prompt_tokens=None, raise_on_request=None):
        self.script = list(script or [])
        self.prompt_tokens = prompt_tokens
        self.raise_on_request = raise_on_request
        self.requests: list[dict] = []
        self.count_calls: list[dict] = []
        self.messages = _Messages(self)
        self.beta = NS(messages=self.messages)


def reference_script(workdir: Path, patch: Path | None) -> list[dict]:
    """A scripted 'agent' that delivers the reference solution through the normal tools, so --mock runs exercise
    evaluation, logging and checkpoints end to end. If the patch is missing or does not apply, it only answers."""
    done = turn({"type": "text", "text": "Done."})
    if patch is None or not patch.is_file():
        return [done]
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "c"
        subprocess.run(["git", "clone", "-q", str(workdir), str(clone)], check=True)
        if subprocess.run(["git", "-C", str(clone), "apply", str(patch.resolve())], capture_output=True).returncode:
            return [done]
        status = subprocess.run(["git", "-C", str(clone), "status", "--porcelain", "-uall"],
                                capture_output=True, text=True, check=True).stdout.splitlines()
        script = []
        for line in status:
            path = line[3:]
            if line[:2].strip() == "D":
                script.append(turn(tool_use("run_shell", {"command": f"rm -f {shlex.quote(path)}"})))
            else:
                script.append(turn(tool_use("write_file", {"path": path, "content": (clone / path).read_text()})))
    return script + [done]


def phase0_script(document: str) -> list[dict]:
    body = ("# Design\n\n| ID | Decision | Reason | Category |\n| --- | --- | --- | --- |\n"
            "| DEC-01 | Orders own order data | mock | module boundary |\n")
    if document.endswith("architecture.md"):
        body += "\n| ID | Decision | Trigger event |\n| --- | --- | --- |\n| DEF-01 | Database | mock |\n"
    return [turn(tool_use("write_file", {"path": document, "content": body})), turn({"type": "text", "text": "Done."})]

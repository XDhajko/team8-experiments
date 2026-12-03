"""Scripted stand-in for anthropic.Anthropic (WP1/WP11 --mock): same calls, no network, no cost."""
from __future__ import annotations

import json
from types import SimpleNamespace as NS


def tool_use(name: str, tool_input: dict, id: str | None = None) -> dict:
    return {"type": "tool_use", "id": id or f"toolu_{name}_{abs(hash(json.dumps(tool_input, sort_keys=True))) % 10**8}",
            "name": name, "input": tool_input}


def turn(*blocks: dict, stop_reason: str | None = None, usage: dict | None = None) -> dict:
    """One scripted assistant response. Plain text blocks: {"type": "text", "text": ...}."""
    has_tool = any(b["type"] == "tool_use" for b in blocks)
    return {"content": list(blocks), "stop_reason": stop_reason or ("tool_use" if has_tool else "end_turn"),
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
        return _Stream(NS(content=blocks, stop_reason=spec["stop_reason"], usage=NS(**spec["usage"])))


class MockClient:
    """script: list of turn() dicts, consumed one per request. prompt_tokens: fixed int or f(call_number)."""

    def __init__(self, script=None, prompt_tokens=None, raise_on_request=None):
        self.script = list(script or [])
        self.prompt_tokens = prompt_tokens
        self.raise_on_request = raise_on_request
        self.requests: list[dict] = []
        self.count_calls: list[dict] = []
        self.messages = _Messages(self)

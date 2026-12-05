"""One agent session (WP1): prompts, tools, caps and the usage ledger.

Caps (protocol "Per-CR loop", decisions D-011, D-014): one ledger, the same as the primary outcome. Before every
request the prompt is counted with the token-counting endpoint (after tool-result clearing); a prompt over 95,000
tokens is not sent (context_cap), and max_tokens is set to the least of: what is left of the output cap (output_cap),
of the total cap (token_cap), and of the session's dollar cap with the prompt priced at the highest input rate
(cost_cap). So no request can cross any of them.

Tool-result clearing (D-017) is the API's server-side context editing: once a prompt passes 60,000 tokens the API
replaces the oldest tool results with a placeholder, at least 30,000 tokens in one batch, keeping the 6 most recent
tool uses; the agent's own turns, the system prompt and every user message stay. The harness never edits messages
already sent: on Haiku 5.5 that would invalidate the agent's earlier thinking (preserved thinking). At most 80 tool calls (tool_cap). A session that ends its turn without a tool
call is done; run.py then evaluates and may continue the same session with feedback (same ledger, same caps).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

import anthropic

from harness.ledger import PRICE_PER_MTOK, SessionLedger
from harness.tools import TOOLS, Tools, changed, snapshot

MODEL = "claude-haiku-5-5"
THINKING = {"type": "adaptive"}
OUTPUT_CONFIG = {"effort": "medium"}
CACHE_CONTROL = {"type": "ephemeral"}  # automatic caching of the last cacheable block
CONTEXT_BETA = "context-management-2025-06-27"
CLEAR_TOOL_USES = "clear_tool_uses_20250919"
CONTEXT_MANAGEMENT = {"edits": [{  # D-017
    "type": CLEAR_TOOL_USES,
    "trigger": {"type": "input_tokens", "value": 60_000},
    "clear_at_least": {"type": "input_tokens", "value": 30_000},
    "keep": {"type": "tool_uses", "value": 6},
}]}


@dataclass(frozen=True)
class Caps:
    total_tokens: int = 3_000_000  # D-022 (D-020 applied after pilot gate 7)
    output_tokens: int = 60_000
    tool_calls: int = 80
    prompt_tokens: int = 95_000
    usd: float = 0.08  # D-018


# worst case for a prompt's price: every token at the highest input rate (a cache write)
_INPUT_WORST = max(PRICE_PER_MTOK["uncached_input"], PRICE_PER_MTOK["cache_write"], PRICE_PER_MTOK["cache_read"]) / 1e6
_OUTPUT = PRICE_PER_MTOK["output"] / 1e6


class InfraError(Exception):
    """API 5xx / connection / persistent rate limit after the SDK's retries. run.py restarts the session once."""


class BillingError(Exception):
    """No credit, spend cap or organisation on hold. Pauses every run (D-008); never an infra error or a failed CR."""


# 402 billing_error and its subclasses; 429 spend caps (RateLimitError subclasses, so they must be caught first)
BILLING_ERRORS = (anthropic.PaymentRequiredError, anthropic.EnforcedSpendLimitReachedError,
                  anthropic.ContractSpendLimitReachedError, anthropic.OrganizationOnHoldError)


def _is_billing(e: anthropic.APIStatusError) -> bool:
    # "Your credit balance is too low to access the Anthropic API" arrives as a 400 invalid_request_error
    return (isinstance(e, BILLING_ERRORS) or getattr(e, "type", None) == "billing_error"
            or "credit balance" in str(e).lower())


def _jsonable(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json", exclude_none=True)
    if isinstance(obj, list):
        return [_jsonable(o) for o in obj]
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        return {k: _jsonable(v) for k, v in vars(obj).items()}
    return obj


def _get(obj, key, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]


@dataclass
class Session:
    client: object
    tools: Tools
    system: str
    caps: Caps = Caps()
    messages: list = field(default_factory=list)
    ledger: SessionLedger = field(default_factory=SessionLedger)
    tool_calls: int = 0
    tool_events: list = field(default_factory=list)
    stop_reason: str | None = None
    refusal: bool = False
    context_management: dict = field(default_factory=lambda: CONTEXT_MANAGEMENT)
    clearings: int = 0  # batches of tool results the API cleared (each rewrites the cached prefix once)
    tokens_cleared: int = 0
    context_edits: list = field(default_factory=list)  # per request: prompt before and after clearing
    _cleared: tuple = (0, 0)  # (tool uses, input tokens) cleared on the previous request

    def request_settings(self) -> dict:
        e = self.context_management["edits"][0]
        return {"model": MODEL, "effort": OUTPUT_CONFIG["effort"], "thinking": THINKING["type"],
                "prompt_hash": _sha(self.system), "tools_hash": _sha(TOOLS), "cache_control": CACHE_CONTROL["type"],
                "context_editing": f"{e['type']} trigger={e['trigger']['value']} "
                                   f"clear_at_least={e['clear_at_least']['value']} keep={e['keep']['value']}"}

    def transcript(self) -> dict:
        return {"messages": _jsonable(self.messages), "tool_events": self.tool_events,
                "context_edits": self.context_edits}

    def _params(self) -> dict:
        return {"model": MODEL, "system": self.system, "tools": TOOLS, "messages": self.messages,
                "thinking": THINKING, "output_config": OUTPUT_CONFIG, "cache_control": CACHE_CONTROL,
                "betas": [CONTEXT_BETA], "context_management": self.context_management}

    def _record_clearing(self, counted, msg) -> None:
        edits = _get(_get(msg, "context_management"), "applied_edits") or []
        edit = next((e for e in edits if _get(e, "type") == CLEAR_TOOL_USES), None)
        uses, cleared = (_get(edit, "cleared_tool_uses", 0), _get(edit, "cleared_input_tokens", 0)) if edit else (0, 0)
        if uses and uses != self._cleared[0]:  # a new batch, not the same cleared set applied again
            self.clearings += 1
            self.tokens_cleared += max(cleared - self._cleared[1], 0)
        self._cleared = (uses, cleared)
        original = _get(_get(counted, "context_management"), "original_input_tokens")
        self.context_edits.append({"request": self.ledger.requests, "prompt_tokens": counted.input_tokens,
                                   "original_prompt_tokens": original, "cleared_tool_uses": uses,
                                   "cleared_input_tokens": cleared})

    def _call(self, fn, **kw):
        try:
            return fn(**kw)
        except anthropic.APIStatusError as e:
            if _is_billing(e):
                raise BillingError(f"{type(e).__name__}: {e}") from e
            if isinstance(e, (anthropic.RateLimitError, anthropic.InternalServerError)) or e.status_code >= 500:
                raise InfraError(f"{type(e).__name__}: {e}") from e
            raise
        except anthropic.APIConnectionError as e:
            raise InfraError(f"{type(e).__name__}: {e}") from e

    def _request(self, max_tokens: int):
        def stream(**kw):
            with self.client.beta.messages.stream(**kw) as s:
                return s.get_final_message()
        return self._call(stream, max_tokens=max_tokens, **self._params())

    def run(self, user_text: str) -> str:
        """Send one user message and loop until the agent stops or a cap is reached. Returns the stop reason."""
        self.messages.append({"role": "user", "content": user_text})
        self.stop_reason = None
        while self.stop_reason is None:
            counted = self._call(self.client.beta.messages.count_tokens, **self._params())
            prompt = counted.input_tokens  # after the API's tool-result clearing: what the request will carry
            if prompt > self.caps.prompt_tokens:
                self.stop_reason = "context_cap"
                break
            left = {  # dict order breaks ties: output, then total, then cost
                "output_cap": self.caps.output_tokens - self.ledger.output,
                "token_cap": self.caps.total_tokens - self.ledger.total - prompt,
                "cost_cap": int((self.caps.usd - self.ledger.usd - prompt * _INPUT_WORST) / _OUTPUT),
            }
            binding = min(left, key=left.get)
            if left[binding] <= 0:
                self.stop_reason = binding
                break
            msg = self._request(left[binding])
            self.ledger.add(msg.usage)
            self._record_clearing(counted, msg)
            self.messages.append({"role": "assistant", "content": msg.content})

            if msg.stop_reason == "refusal":
                self.refusal = True
                self.stop_reason = "done"
            elif msg.stop_reason == "max_tokens":
                # never run tools from a turn cut off mid-output
                self.stop_reason = binding
            elif msg.stop_reason == "pause_turn":
                continue
            else:
                uses = [b for b in msg.content if getattr(b, "type", None) == "tool_use"]
                if not uses:
                    self.stop_reason = "done"
                elif self.tool_calls + len(uses) > self.caps.tool_calls:
                    self.stop_reason = "tool_cap"
                else:
                    self.messages.append({"role": "user", "content": [self._execute(b) for b in uses]})
        return self.stop_reason

    def _execute(self, block) -> dict:
        before = snapshot(self.tools.root)
        content, is_error, exit_code = self.tools.run(block.name, block.input)
        self.tool_calls += 1
        self.tool_events.append({
            "index": self.tool_calls, "tool": block.name, "input": _jsonable(block.input),
            "exit_code": exit_code, "output": content, "files_changed": changed(before, snapshot(self.tools.root)),
        })
        result = {"type": "tool_result", "tool_use_id": block.id, "content": content}
        if is_error:
            result["is_error"] = True
        return result

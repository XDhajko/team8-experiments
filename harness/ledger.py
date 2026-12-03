"""Token and dollar accounting for one session (WP1). The global spend guard lives in orchestrate.py (WP11)."""
from __future__ import annotations

from dataclasses import dataclass, field

# Claude Haiku 5.5, USD per million tokens, prompts <= 100K tokens (protocol "Prices used").
# The prompt-size guard (95K) keeps every request in this tier.
PRICE_PER_MTOK = {"uncached_input": 0.10, "cache_write": 0.125, "cache_read": 0.01, "output": 0.50}


def _get(usage, name: str) -> int:
    value = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
    return int(value or 0)


@dataclass
class SessionLedger:
    uncached_input: int = 0
    cache_read: int = 0
    cache_write: int = 0
    output: int = 0
    requests: int = 0
    per_request: list[dict] = field(default_factory=list)
    infra_attempt_tokens: int = 0

    @property
    def total(self) -> int:
        """The primary outcome: every token sent or received, cached or not."""
        return self.uncached_input + self.cache_read + self.cache_write + self.output

    @property
    def usd(self) -> float:
        return sum(getattr(self, k) * p for k, p in PRICE_PER_MTOK.items()) / 1_000_000

    def add(self, usage) -> dict:
        row = {
            "uncached_input": _get(usage, "input_tokens"),
            "cache_read": _get(usage, "cache_read_input_tokens"),
            "cache_write": _get(usage, "cache_creation_input_tokens"),
            "output": _get(usage, "output_tokens"),
        }
        for k, v in row.items():
            setattr(self, k, getattr(self, k) + v)
        self.requests += 1
        self.per_request.append(row)
        return row

    def mark_infra_attempt(self, tokens_before: int) -> None:
        """Tokens spent since tokens_before belong to an attempt that ended in an infrastructure error."""
        self.infra_attempt_tokens += self.total - tokens_before

    def as_log(self, tool_calls: int) -> dict:
        """The `usage` block of contracts/log_schema.json."""
        return {
            "uncached_input": self.uncached_input, "cache_read": self.cache_read,
            "cache_write": self.cache_write, "output": self.output, "total_tokens": self.total,
            "requests": self.requests, "tool_calls": tool_calls, "usd": round(self.usd, 6),
            "per_request": self.per_request, "infra_attempt_tokens": self.infra_attempt_tokens,
        }

#!/usr/bin/env bash
# Run one command with ANTHROPIC_API_KEY set. The key is never exported in login shells,
# so Codex workers and other tools do not inherit it.
# Usage: scripts/with_key.sh uv run python -m harness.orchestrate matrices/pilot.yaml
set -euo pipefail
f="${TEAM8_KEY_FILE:-$HOME/.config/team8/anthropic.env}"
[ -r "$f" ] || { echo "missing $f" >&2; exit 1; }
set -a; . "$f"; set +a
exec "$@"

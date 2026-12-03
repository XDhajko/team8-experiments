#!/usr/bin/env bash
# Run one ad-hoc command with ANTHROPIC_API_KEY set (the orchestrator does not need this: it reads harness/.env
# itself). The key is never exported in login shells, so Codex workers and other tools do not inherit it.
set -euo pipefail
f="${TEAM8_KEY_FILE:-$(dirname "$0")/../harness/.env}"
[ -r "$f" ] || { echo "missing $f" >&2; exit 1; }
set -a; . "$f"; set +a
exec "$@"

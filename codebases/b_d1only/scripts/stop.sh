#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

for file in run/*.pid; do
    [ -f "$file" ] || continue
    pid=$(cat "$file")
    kill "$pid" 2>/dev/null || true
    rm -f "$file"
done

#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p run

if [ -f run/shop.pid ] && kill -0 "$(cat run/shop.pid)" 2>/dev/null; then
    exit 0
fi

python=$(uv run --no-sync python -c 'import sys; print(sys.executable)')
nohup "$python" -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}" \
    </dev/null >run/shop.log 2>&1 &
echo "$!" >run/shop.pid

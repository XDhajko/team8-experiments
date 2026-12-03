#!/bin/sh
set -eu
mkdir -p run
nohup python app.py </dev/null >run/shop.log 2>&1 &
echo "$!" >run/shop.pid

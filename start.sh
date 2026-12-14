#!/usr/bin/env sh
# Start command for hosts that ask for a shell script (bothost, panels, PaaS).
# Same process as `python -m bot`: unbuffered so the log shows the boot lines
# the moment they happen, not when the buffer flushes on exit.
set -eu

cd "$(dirname "$0")"

export PYTHONUNBUFFERED=1
exec python -m bot

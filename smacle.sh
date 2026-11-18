#!/bin/sh
# SMACLE launcher for Linux (advanced users). Double-click it, or run ./smacle.sh; keep its window open while you use SMACLE.
cd "$(dirname "$0")" || exit 1
exec python3 smacle.py "$@"

#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if command -v python3.12 >/dev/null; then python3.12 -m venv .venv; else python3 -m venv .venv; fi
fi
if [ ! -f .venv/installed-31.flag ]; then
  .venv/bin/python -m pip install -r requirements.txt
  touch .venv/installed-31.flag
fi
exec .venv/bin/python run.py

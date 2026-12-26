#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if command -v python3.12 >/dev/null; then python3.12 -m venv .venv; else python3 -m venv .venv; fi
fi
.venv/bin/python -m pip install -r requirements.txt -r requirements-studio.txt
.venv/bin/python model_setup.py --multimodal --studio --extended
touch .venv/installed-40.flag
echo "Installation complete. Run sh start.sh or restart your existing server."

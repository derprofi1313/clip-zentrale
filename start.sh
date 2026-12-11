#!/usr/bin/env bash
# Clip-Zentrale (browser UI) -> http://127.0.0.1:7870
set -euo pipefail
cd "$(dirname "$0")"
PY="ViralCutter/.venv/bin/python"
if [ ! -x "$PY" ]; then
  echo "Noch nicht installiert - bitte zuerst ./install.sh ausfuehren." >&2
  exit 1
fi
exec "$PY" control_center/server.py "$@"

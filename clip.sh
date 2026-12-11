#!/usr/bin/env bash
# Command line: ./clip.sh <video file | Twitch/YouTube link> [--clips 10 --range 1:00:00-2:00:00 -y]
set -euo pipefail
cd "$(dirname "$0")"
exec ViralCutter/.venv/bin/python clip_stream.py "$@"

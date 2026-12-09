#!/usr/bin/env bash
# Standing interaction regression suite: real Chromium pointer gestures for drawing coverage.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_drawing_gesture_i040.py
bash scripts/validate_interactions_i039.sh

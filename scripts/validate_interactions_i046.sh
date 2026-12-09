#!/usr/bin/env bash
# Standing i046 terrain line-of-sight and wheel-input checks.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
node tests/terrain_overlook_i046.cjs
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i046_overlook_zoom.py
bash scripts/validate_interactions_i045.sh

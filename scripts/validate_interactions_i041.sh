#!/usr/bin/env bash
# Standing i041 regression checks; inherited UI fixtures reflect the newly approved summit semantics.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
node tests/terrain_overlook_i041.cjs
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i041_overlook_and_draw.py
bash scripts/validate_interactions_i040.sh

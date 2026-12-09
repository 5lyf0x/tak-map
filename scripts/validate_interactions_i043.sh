#!/usr/bin/env bash
# Standing i043 geometry, runtime deployment, altitude, and all-shape picker checks.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
node tests/terrain_overlook_i043.cjs
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i043_release.py
bash scripts/validate_interactions_i042.sh

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i048_range_rings.py tests/test_i048_terrain_analysis.py
python tests/_browser_range_rings_i669.py
bash scripts/validate_interactions_i047.sh

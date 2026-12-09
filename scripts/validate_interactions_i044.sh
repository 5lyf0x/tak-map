#!/usr/bin/env bash
# Standing point property layout and import provenance checks.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i044_point_properties.py
bash scripts/validate_interactions_i043.sh

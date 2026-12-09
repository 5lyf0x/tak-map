#!/usr/bin/env bash
# Standing point relocation checks and inherited i041 interaction suite.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i042_point_move.py
bash scripts/validate_interactions_i041.sh

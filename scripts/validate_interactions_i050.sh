#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
bash scripts/validate_interactions_i049.sh
python -m pytest -s -q -p no:cacheprovider tests/test_i050_elevation_viewport.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i045_user_settings.py
bash scripts/validate_interactions_i044.sh

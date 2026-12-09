#!/usr/bin/env bash
# Standing i047 animated wheel and Local Data icon regressions.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i047_zoom_icons.py tests/test_i682_local_data_persistence.py::test_terrain_overlook_retry_is_idempotent
bash scripts/validate_interactions_i046.sh

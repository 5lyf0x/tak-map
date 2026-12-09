#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
python -m pytest -s -q -p no:cacheprovider tests/test_icon_registry_i037.py tests/test_i045_user_settings.py tests/test_i048_range_rings.py tests/test_i048_terrain_analysis.py
python tests/private_rings_i049.py
python tests/browser_private_rings_i049.py

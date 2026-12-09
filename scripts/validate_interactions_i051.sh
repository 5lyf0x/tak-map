#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
python -m pytest -s -q -p no:cacheprovider tests/test_icon_registry_i037.py tests/test_i051_usb_maps.py tests/test_i051_usb_browser.py tests/test_i048_terrain_analysis.py tests/test_i050_elevation_viewport.py
python scripts/test_offline_perf_i003.py
python scripts/test_offline_perf_i003_browser.py
python scripts/test_basemap_prefs_i699_browser.py
python scripts/test_offline_card_i699_browser.py

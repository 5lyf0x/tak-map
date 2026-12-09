#!/usr/bin/env bash
# Focused standing regression suite. Requires Python pytest, Playwright, Chromium and Node.js.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
node tests/terrain_overlook_i037.cjs
node tests/terrain_overlook_i038.cjs
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_icon_registry_i037.py
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_i039_interactions.py tests/test_map_tool_priority_i037.py tests/test_chat_window_i034.py
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_terrain_overlook_ui_i037.py tests/test_terrain_overlook_i038.py
python -m pytest -q -p no:cacheprovider --disable-warnings tests/test_mesh_projection_i036.py tests/test_i673.py::I673::test_ndm_sample_native_sqlite tests/test_i682_local_data_persistence.py::test_terrain_overlook_retry_is_idempotent

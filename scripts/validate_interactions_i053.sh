#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.
python -m pytest -s -q -p no:cacheprovider tests/test_i053_settings_click.py tests/test_i052_account_menu.py tests/test_icon_registry_i037.py tests/test_i045_user_settings.py
python scripts/test_accounts_i512_browser.py
python scripts/test_account_header_i005_browser.py

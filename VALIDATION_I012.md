# i012 validation

Baseline: exact i011 archive SHA-256 6545583bf636bf6d14ca4082b3e8478082b777880fbfaf784912ad09e44a2700, untouched.

- PASS Chromium `scripts/test_ui_i012_browser.py`: actual Mesh fragment/context/theme with mocked map/API; compact data rows, 64px detail symbol, 46.8px MIL and 36px custom Mesh marker sizing, coordinates copied, equal-width separated buttons, raw editor fields absent, icon-registry selection save, shape color/opacity swatches, whole-meter height, capitalized line style, scoped deletion confirmation/cancel/commit.
- PASS inherited i011 UI fixture: selection/edit/save, head refresh, narrow viewport, no editor on selection, close behavior and representative theme.
- PASS inherited i007 browser fixture: coordinate copies, invitation UI and route editing.
- PASS inherited i010 PLI browser fixture: scope fusion, lifecycle, reappearance, read-only details and visibility.
- PASS 24 Python Mesh/PLI tests (i009, i007, i008, i010), including localhost exchange, replay and lifecycle.
- PASS Node syntax for changed core, icon registry and embedded Mesh JS; installer shell syntax; dashboard Python AST parse; static native renderer size/anchor assertions.

Limitations: browser fixtures use mocked maps/API and registry selection; native local icon restoration is verified at source level, not through a production map. No live installation, exhaustive UI review, 3D rendering or cross-app runtime PLI verification. Existing i010/i011 limitations remain. No XTAK plugin changes.

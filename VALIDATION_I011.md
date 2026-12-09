# i011 validation

Baseline: exact i010 archive SHA-256 0a95083165fd2d15ba37944fa3376ce6be1becef3d03527343065f61fb7fd4af, untouched.

- PASS Chromium isolated fixture `scripts/test_ui_i011_browser.py`: actual Mesh fragment, native context controller, shared stylesheet and sizing module; safe text rows, no editor on click or mutation; head update, explicit edit, cancel/save with latest head, narrow 320px browser, long string wrapping, close persistence and deletion, representative theme.
- PASS updated `scripts/test_mesh_pli_i010_browser.py`: real frontend module, mocked map/API, read-only existing pane, scope fusion, invalid marker, map removal, retained last-known data in peer details, reappearance and visibility.
- PASS existing `scripts/test_mesh_i007_browser.py`: join code/QR, coordinate copy, route edit.
- PASS 24 Python tests (i009 7, i007 5, i008 1, i010 PLI 11), including inherited localhost exchange and PLI thresholds, replay and background UDP.
- PASS Node syntax for changed context, package sizing, embedded Mesh JS and PLI JS; shell syntax; effective dashboard import, version and active theme/runtime references. Local environment emitted existing missing installed MIL-STD catalog warning during import.

Limitations: mocked map/browser API, not a live deployment. No exhaustive modal-by-modal visual acceptance, full production browser startup or 3D Mesh/PLI rendering validation. Existing native editors are not converted into new Mesh editing modals; original explicit editing layouts preserved. No new PLI protocol work, live GPS cross-app conformance or Gateway fusion changes. Native platform alert/prompt dialogs remain browser-owned. All retained i010 limitations apply. No claims of global minimum widths or pixel-perfect coverage; test actual operational layout on the server before promotion.

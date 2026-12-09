# i022 validation
Baseline i021 exact SHA-256 and ZIP CRC: PASS.
36 existing focused pytest tests passed (Mesh/backend and Chromium UI fixtures) before final small geometry center fixes. Node source-function test passed for circle geodesic radius, local circle metadata, explicit rectangle identity, square equal sides, rectangle orthogonality after final fixes. JS syntax and Python compilation checked. Browser fixtures are not live server integration. All 45 EUD PNGs match original VEIL r93 archive byte-for-byte.

# TAK Map 1.5.0-i022
- Shape-specific geometry editing: circle single radius handle and fixed center; square equal-side corner constraints; rectangle orthogonal corner constraints; ellipse axis handles; polygon/freeform vertex handles. Detect local drawing shape metadata and recover circle/ellipse dimensions from available geometry.
- Chat: Send left, settings dialog, right-aligned Read receipts checkbox; Enter sends and Shift+Enter inserts newline; resizable window and layout preferences through existing account API.
- Original VEIL EUD assets: 45 byte-identical PNGs, 15 color variants, current/stale/invalid mapping for remote Mesh and conventional markers; 2D and terrain/3D paths. Existing own-position marker retained.
- Retain i021 button spacing, deletion scopes, GeoChat integration and Mesh transport features.

Limitations: full editor-to-publisher synchronization coverage, exact rotated ellipse roundtrip, native/gateway EUD identity correlation, 3D field rendering, comprehensive per-peer protections, publisher-only reconciliation, SQLite lifecycle and normative cross-app v6 conformance not completed or independently verified. Existing square identity may be inferred from equal sides when explicit metadata is absent. No protocol changes. Account layout persistence and map rendering require installed-server verification.

# i007 validation — isolated source candidate

- PASS exact i006 SHA-256 and internal baseline manifest.
- PASS five new native codec and scoped persistence tests: KML/CoT circle colors, five route modes, preserved route links/metadata, marker status/speed/location, polygon area, stale edit rejection, paused edits and local hide.
- PASS three inherited v3 backend tests, including actual encrypted localhost TCP synchronization, both peers registered without discovery, isolated Mesh journals, retired legacy rejection.
- PASS ten inherited Mesh store/wire unit tests.
- PASS real backend import; isolated real local catalog point edit and published head update with stable UID.
- PASS Chromium fixture: enrollment dimensions, Join by Code, Copy Code, Save QR button, clipboard writes for point and route endpoints, Flying/Tertiary submitted in edit request.
- PASS Chromium inherited journal fixture: 20/40/45 entries, search resets cursor.
- PASS Chromium basemap fixture: import/removal preservation, offline alphabetical order, latest-enabled offline on top, scroll offset retained on toggle.
- PASS Python compile, JavaScript syntax, Bash installer syntax.

No deployed Linux installation, field-device round trip, real QR download/scanning, real Cesium render, or comprehensive multi-geometry end-to-end test performed. Missing external MIL-STD catalog warning in isolated backend is pre-existing. See release notes for outstanding limitations.

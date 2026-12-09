# i008 validation — isolated development candidate

PASS original i007 SHA-256 matches provided checksum.
PASS focused backend test: encrypted discovery callsign persistence across database reopen, stale announcement handling, author/relayer separation, unknown application, native symbol metadata, visible/hidden objects, projection error count.
PASS 3 inherited v3 tests (including real encrypted localhost TCP reconciliation); 5 inherited property codec tests; 10 inherited Mesh store/wire tests.
PASS Chromium fixture with real native military resolver/catalog and actual SVG assets, simulated map API: CoT-only marker, late catalog loading, missing-artwork visibility, per-object error isolation, pane priorities, diagnostic counts, journal callsign and UID details.
PASS inherited Chromium journal infinite scrolling, enrollment and GPS clipboard/route editor, basemap scroll/ordering tests.
PASS backend import with isolated data directory, effective version and one i008 fragment; Python syntax, mesh JavaScript syntax, Bash installer syntax.

Pre-existing isolated backend warnings: Python invalid escape sequences in older embedded JS, missing system-installed MIL-STD catalog. The fixture uses the bundled catalog instead.
NOT TESTED: live XTAK/TAK Rig interoperability or deployed Linux installation, actual Leaflet/Cesium rendering, user's exact missing marker payload, comprehensive custom/status icon combinations. Application metadata not supplied remains unavailable.

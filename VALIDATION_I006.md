# i006 development candidate validation

- PASS: Original i005 archive SHA-256 matches release record.
- PASS: Existing Token Mesh store and wire unittest suites (10 tests).
- PASS: New i006 tests (3 tests; independent memberships, strict invitation model, retired UUID, timestamp-insensitive repeat SEND, local offline removal, historical metadata, 20-row snapshot cursor, search, visibility, encrypted TCP bidirectional synchronization).
- PASS: Real Handler simulation (ordinary authenticated user, unauthenticated rejection, HTTPS and cross-origin rejection, native point CoT publication, status, objects, journal and config).
- PASS: Chromium journal fixture (20, 40, 45 rows with actual scrolling; full-search reset; no JS errors).
- PASS: Inherited i696 imported basemap stack browser suite and i699 offline card browser suite.
- PASS: Modified JavaScript syntax, backend import, Bash installer syntax.
- NOT TESTED: Device interoperability, full map-click/create/registry workflow in the assembled deployed application, live offline tile download, full browser overlay lifecycle, physical server deployment, actual installed icon catalog and exact historical icon rendering. The isolated test host lacks the external MIL-STD catalog (preexisting dependency).
- INCOMPLETE: Native multi-scope deletion/local-only suppression, automatic native edit publication, full legacy content conversion, file transfer, geometry/3D projection fidelity. No production readiness claim. See RELEASE_NOTES_I006.md.

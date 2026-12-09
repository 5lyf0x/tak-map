# TAK Map v1.5.0-i008 — development candidate

Baseline: exact i007 archive (SHA-256 f7039800505e8953259633d7f32c9de3269c597c8680415f44fbd35166cb199a).

- Mesh point rendering and historical journal icons now use the existing native military resolver (including reviewed aliases) and custom registry paths. Approximate military fallback results are not treated as exact; unavailable artwork gets a visible question-mark indicator with a clickable marker. Live DOM icon elements retain image-load/error handlers. The same icon holder is used in properties. Late catalog loads update existing icon holders.
- Dedicated shape/point panes and explicit center anchor put points above synchronized shapes. A render exception is isolated to its object. Per-Mesh counts distinguish projected/rendered, hidden, unsupported/non-map, errors, and missing/pending artwork.
- Additive per-membership SQLite peer identity table populated by decrypted discovery announcements. Journal resolves the operation origin against the last-known peer callsign, not the relayer, and exposes device UID in details. Preserve unknown app names; only explicit matching author metadata, supplied peer app metadata, or local TAK Map identity is used. Last-known callsigns are not necessarily historical callsigns. Group-key authentication is not individual identity attestation.
- Existing operation records, keys, heads, tombstones, local hiding and wire formats remain intact. No Android or GitHub updates.

Limitations: actual missing marker's raw CoT was not supplied; field reproduction remains pending. Chromium fixture uses a simulated map API, the actual native military resolver and local SVG assets; not a full production Leaflet/Cesium run. Custom assets and every historical icon/status combination require live validation. D5.2 does not explicitly announce an application name; unavailable is expected. Historical authors who have never been observed cannot be reconstructed. Full 3D projection, legacy conversion, file transfers and automatic publication from all older local editors remain deferred as in i007.

Use a new extraction directory and back up deployed data before installing. Keep i007 unchanged for rollback.

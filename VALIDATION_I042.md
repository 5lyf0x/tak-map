# TAK Map 1.5.0-i042 — validation

Baseline i041 SHA-256 verified against the original published checksum (6a1e71f0c4f96e033dc3ec8d8699167479e89bb27950e5a9fdcc3caee32bd076); all 6,473 internal manifest entries verified before editing.

Final targeted run: 3 passed. Chromium pointer gestures exercised the shipped centered dialog, 2D and 3D deterministic adapters, live coordinate display, dialog suspension/reopening, cancel, Escape, local and Mesh save payloads, identity and revision fields, no writes before Save. Production Local Data catalog and real temporary Mesh store test verified saved coordinates, original UID, name/remarks, existing scoped revision update, and stale edit rejection. Final run after viewport/pointer guards: 3 passed, 8 inherited warnings. Earlier target run also passed.

Inherited i041 browser suite: 4 passed. Numerical checks: 12 i041 and 19 inherited (31 total) passed. The combined standing runner was interrupted after these groups and before completing the i040 gesture tests. A separate grouped Icon Registry/i039/map priority/chat attempt showed seven passing progress markers before interruption, without a completed summary. Do not treat either interrupted run as a full pass. Full historical suite not run. The new standing runner includes all inherited tests.

PASS Python AST and backend import, version/assembled login HTML, exactly one active point move script in assembled map HTML, manifest version/count, Node syntax and Bash syntax. Inherited invalid-escape warnings and absent system MIL-STD catalog warning were observed.

Limitations: Chromium tests use deterministic Leaflet/Cesium adapters, not live map engines. Actual deployed map rendering, point visibility/projection in 3D, real peer delivery, and upgrade installation were not tested. No source edits were made to terrain analysis, drawing handlers or backend property codecs. Existing local/mesh save semantics and data preservation mechanisms remain unchanged. Existing height is preserved when relocating horizontally. No changes to the legacy conventional TAK Server point editor.

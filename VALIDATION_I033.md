SOURCE ONLY — TAK Map v1.5.0-i033
Baseline: tak-map-v1.5.0-i032.zip
Baseline SHA-256: 256bab347e2a42c5b57852b5f2c94b3d43e351ce81ae21d7027ea922f419bc5c

Final focused regression: 26 passed, including Chromium delayed send, 20-message burst/FIFO exact-ID retry, modal visibility and continuous dwell, single-flight refresh, signed same-sender order with equal/rollback timestamps, keyset history pages, oldest text priority, per-peer tracking, existing callsign, verification, receipt and actual local encrypted priority exchange. A broader pytest command timed out after 30 progress dots; no complete broad-suite result, and the inherited legacy FILE failure was not retested to completion. No production server upgrade, live device interoperability or latency certification. Premature read root cause not proven by the field report; guard and diagnostics mitigate likely UI causes, but another authorized session may legitimately read. Browser-only unadmitted data remains volatile on reload, and FIFO is per browser/identity, not a global distributed click order. Arbitrary cross-device clock order is not guaranteed.

--- seal-map.log ---
..........................                                               [100%]
26 passed in 24.28s

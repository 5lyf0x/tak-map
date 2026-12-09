# i015 focused validation

- Exact i014 ZIP SHA-256 checked; baseline SHA256SUMS 6,312 entries passed. Frozen v6 specification unchanged.
- 71 focused unittest executions passed, including 8 new relay/resource tests and inherited Mesh wire, object, PLI, v6, FILE and Chat codec tests. Imported test classes can repeat cases; this is executed test count, not unique specification acceptance IDs. Python 3.13 emitted inherited unclosed SQLite connection ResourceWarnings; not fixed here.
- New tests: strict capability types, durable relay and fork quarantine, receipt eligibility/scope, ciphertext-only DM relay, cursor paging across restart, actual encrypted three-node store-and-forward, no chat negotiation for no-hint peer, opt-in and weather-only policy, deadline and reservation release.
- Large upload suite: 13 executed tests passed (includes repeated inherited v6 tests); actual 536,870,912-byte synthetic API upload and real encrypted loopback, SHA-256 c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908 matched. API auth/body simulated; no live nginx or field throughput claim.
- 10 existing backup pytest tests passed; no live systemd backup/restore performed.
- Actual VEIL r93 publisher nine synthetic product categories, repeat sync and tombstones passed via encrypted reconciliation. No RF hardware.
- Chromium FILE/weather and PLI fixture tests passed; API/Leaflet mocked.
- Syntax, archive manifest, CRC and fresh extraction/source comparison recorded in external final report. No install performed except rejection guard.

Partial candidate only. See release notes for incomplete work and limitations. No full v6 conformance claim.

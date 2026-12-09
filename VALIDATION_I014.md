# i014 focused validation

Exact i013 source hash and all 6303 manifest checks passed before editing. Frozen spec SHA-256 verified. Final source-only ZIP checks separately recorded in external validation file. No production deployment.

## Results
- 51 focused Python unittest tests passed: 37 inherited Mesh/PLI cases, 6 i013 v6 cases, 4 new Chat codec cases, 4 upload/restart/backup/auth cases. Three relevant tests rerun successfully after final guard changes. 10 existing backup pytest cases passed before final guard relocation (legacy unchanged).
- Actual independently extracted VEIL r93 publisher converted and encrypted-synchronized all nine synthetic product categories, verified exact category classification/read-only status, repeat synchronization, tombstones, empty projection after expiry. Prior two-product fixture also passed. No RF receiver involved.
- Actual staged 512 MiB (536,870,912 byte) API-handler upload followed by encrypted loopback peer transfer, verified content hash c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908. 16.909 seconds test, 17.60 seconds wall, combined process peak RSS 107596 KiB (~105.1 MiB). Synthetic streaming body and auth stub for API transfer; real secure peer transport. This is not a measurement of browser/network/proxy throughput or incremental per-transfer memory.
- Chromium simulated API/Leaflet fixture: nine weather controls, native gridded palette/no outlines, category visibility, file upload retry ID, received list and weather-only publication exclusion. Existing Chromium PLI fixture passed. A real navigation fixture was blocked by browser policy; rerun used set_content with mocked network/UUID. No live authenticated browser/nginx deployment.
- Actual backup helper test used temporary state and simulated service state, verifies external content included, refuses live backup, refuses selective restore, rejects missing payload. No actual systemd service stopped; no production recovery test.
- Chat codec tests cover canonical JSON, malformed values, signed group, tamper/high-S rejection, recipient fingerprint gating, DM ciphertext/AEAD, receipt signature only. No runtime chat functionality or independent review.
- Python AST, embedded Mesh JavaScript syntax, Bash syntax passed. Python 3.13 reports existing invalid-escape warnings in inherited large dashboard code. Installer without opt-in exited 1 before installation actions.

## Compliance disposition
Partial laboratory candidate. Full spec conformance, independent cross-app and physical-server tests not complete. See RELEASE_NOTES_I014.md for open gates. No claim of complete Chat or production-safe restore.

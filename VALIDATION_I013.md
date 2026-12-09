# i013 partial candidate validation

Baseline: exact tak-map-v1.5.0-i012.zip SHA-256 c8f7079244a992c4620640e6d80de430832a24830043aa61995a02b39ef5d915; original 6,298 manifest checksums verified before changes. Frozen TMS-FINAL 6.0 SHA-256 9559de1cc9f210d2dc50a2b23432a013eecb68f0ff4937e0664ed1975e8dd4cd. Reference VEIL r93 actual extracted publisher used in host integration test.

## Focused automated test results
- 37 inherited tests passed (journal and wire 10; i006 3; i007 5; i008 1; i009 7; PLI i010 11).
- Six new tests passed: paginated fixture inventories 0, 1, 670, 5,000, 10,000; malformed page rejection; independent capabilities and payload/chunk boundaries; snapshot cutoff; actual encrypted 34,603,009-byte transfer with content verification; weather membership and PLI policy.
- One actual VEIL r93 publisher interoperability test passed: native AREA radar and POINT METAR, encrypted reconciliation, repeat synchronization and tombstones.
- Separate full 512 MiB encrypted TAK Map-to-TAK Map loopback test passed on the same content-addressed storage code (before addition of installer opt-in guard). 536,870,912 bytes, SHA-256 c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908. Test duration 16.425 s, process wall 17.23 s; combined two-peer process peak RSS 108,476 KiB (~106 MiB). Earlier incremental SQLite BLOB write design peaked at 1,159,824 KiB and was rejected. These are host measurements, not field throughput or measured per-transfer incremental memory.
- Python compilation, embedded Mesh JavaScript syntax and Bash installer syntax passed. No full browser runtime validation of new Files/weather UI. No actual installation or full-app regression.

## Release disposition
PARTIAL LAB-ONLY CANDIDATE. Mesh Chat is not implemented, outbound user FILE publication absent, complete weather controls and products unverified, legacy/current cross-app interoperability and storage backup/restore incomplete. No claim of full TMS-FINAL 6.0 conformance. See RELEASE_NOTES_I013.md. The installer requires explicit laboratory opt-in and manual verified offline backup/snapshot; it has not been executed on a live server. Existing payload BLOB read support requires Python 3.11+. The current full-package integrity check is separate from runtime verification.

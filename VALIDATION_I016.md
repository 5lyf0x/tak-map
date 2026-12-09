# i016 validation

- i015 source archive hash and all 6,317 baseline manifest entries verified; frozen v6 specification unchanged.
- 78 focused unittest executions passed after final changes (includes repeated inherited cases, not unique specification acceptance IDs). Seven new account/migration/Java vector tests included. Inherited SQLite ResourceWarnings remain. New tests cover separate identities with equal callsigns, retry and restart, group/DM, explicit mutual verification, third-account privacy, missing protection key, weather-only exclusion, local snapshot migration, native point/FILE/tombstone preservation, repeated migration, stale preview rejection, and Java crypto interoperability with Python-supplied canonical bytes.
- 13 large-file suite executions passed, including actual 536,870,912-byte synthetic API body plus encrypted peer transfer, SHA-256 c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908. API authorization/body simulated.
- 10 selective backup regression tests passed. No live restoration performed.
- Independent i012 source runtime encrypted bidirectional point exchange passed (no Chat/v6 offer).
- Actual VEIL r93 publisher nine synthetic weather categories, repeated synchronization and tombstones passed over encrypted TCP. No RF hardware.
- Chromium fixtures passed for new Chat widget (text-only output, group send/read, scoped EUD action, unverified direct send blocked, collapse), existing FILE and weather controls, PLI behavior. Mocked APIs and map; not live authentication or field validation.
- Standard install guard removed; Bash syntax checked, actual installation not performed. No separate activation environment variables in the active installer or Chat runtime.
- Python/JavaScript syntax and package verification recorded in external validation report. No complete normative conformance claim. See RELEASE_NOTES_I016.md for outstanding implementation and test limitations.

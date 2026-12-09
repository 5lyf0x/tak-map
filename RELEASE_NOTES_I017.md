# TAK Map 1.5.0-i017

Baseline: i016 SHA-256 `d8eefdf9c9860081dfbdf5508040cf22fccf998047b307bea031acb1ac36f0ff`. Frozen Token Mesh v6 specification unchanged (`9559de1cc9f210d2dc50a2b23432a013eecb68f0ff4937e0664ed1975e8dd4cd`). This is a partial implementation increment, not completed v6 conformance.

## Changes
- Account-scoped indexed history pagination; additive conversation metadata backfill from encrypted existing history, stable cursor ordering, unread counts, horizontally scrollable selectable conversation tabs and explicit Load older messages control. Private text remains encrypted at rest; conversation IDs are index metadata. The old selector remains available. The browser test covers pagination and switching, not live session authentication or every UI lifecycle scenario. Previously loaded older pages do not automatically refresh all receipt statuses.
- Persist the known nonblocked endpoint snapshot for each new outgoing message. Report known delivered/read counts and later recipients separately. Existing pre-i017 messages have no historical snapshot and return a null denominator. Group UI displays room Pending/Sent state separately from per-endpoint receipts; the existing status field remains compatible with older callers. Index receipts by message ID and backfill earlier receipt records.
- Limit pending account dependency hints to 256 per Mesh (each corresponding relay record is at most 16 KiB). Excess hints do not block group message ingestion; explicit trust verification replays durable relay records. This is not full pending/dependency or per-peer abuse certification.
- Check local account registry during endpoint actions and background processing; disabled/deleted accounts and accounts requiring password change are refused. Previously unknown remote account scopes require a current authenticated login to bind their realm. For remote accounts, enforce the current enabled/configured OTS realm; actual remote account revocation checks remain outstanding. Previously published signed relay records cannot be recalled.
- Detect sequence rollback relative to the local relay's existing signed records and refuse new sequences when a higher watermark or fork is present. This does not establish a safe sequence watermark after a full relay/account backup rollback. Protected identity export/import and complete restoration remain outstanding.
- Add a progress-based V3 session watchdog: close sockets after 180 seconds without completed encrypted frame progress, retaining the inherited 24-hour absolute ceiling and per-frame deadlines. Not byte-level resume or slow-link field certification.
- Reclaim aged orphan content-addressed payloads and publication staging files under the journal writer lock, retaining every existing journal payload reference (including historical operations). Run periodically on enabled memberships. No journal compaction policy changes.
- Add independent Java typed-field canonicalization fixture for a DM record, with canonical header/body equality, signature verification in both directions and Java decryption. This is a standalone JDK vector, not actual Android application or all record-kind conformance.
- Preserve normal versioned source handoff and standard installation with no lab modes or special installation variables. All existing state filenames are retained for upgrade compatibility.

## Outstanding implementation and validation
- Chat: conventional TAK GeoChat; protected identity export/import; full sequence rollback protection; actual remote account revocation; full per-peer abuse/storage quotas, read-receipt configuration and history/UI lifecycle validation.
- Recovery: complete offline Mesh restoration and sequence protection. Existing unsafe selective v3 restore protection remains (it is not a package installation mode).
- Transport/native integration: full interrupted transfer recovery and snapshot/compaction protection; native editor and multi-Mesh deletion coverage; inherited SQLite connection warnings not comprehensively audited.
- Map: Cesium objects/PLI, EUD correlation, shape styling parity, remaining FIS-B renderer/publisher-only refinements and native NDM terrain provider not implemented in i017.
- Cross-app: complete normative P01–P15, C01–C22, V601–V612  acceptance evidence remains incomplete. Actual TAK Rig/Data Sync/Mesh Chat/Core interoperability, full VEIL field test, live nginx/authentication, actual server installation and signed device upgrades not performed. No new claim of full conformance.

Install from a fresh versioned directory with `sudo ./install.sh`.

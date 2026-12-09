# TAK Map v1.5.0-i013 — PARTIAL LABORATORY CANDIDATE

This is not a production release or a claim of TMS-FINAL 6.0 conformance. It does not meet the full requested five-workstream scope. Mesh Chat Profile 1 is **not implemented** and is not advertised. Do not upgrade the operational server with this archive.

## Implemented candidate changes
- Scoped objectSync capability negotiation; legacy limit and single-frame SUMMARY fallback; v6 paginated SUMMARY with target 80 KiB and unchanged 96 KiB frame and 48 KiB payload chunks. Snapshot, page ordering, count, scope and bounds checks.
- Stream FILE payloads through private temporary files, SHA-256 validation, immutable content-addressed files and journal references; read existing SQLite BLOBs through Python 3.11+ incremental BLOB API. Metadata history and FILE projection do not materialize binary payloads. Authenticated scoped download/list endpoints, but no outbound user upload/publication workflow.
- Bounded inbound large-transfer slots and per-membership payload storage quota; local non-FILE limit remains 32 MiB. Session cap extended to 24h with existing socket idle timeout. Full reservation accounting, slow/stalled transfer and restart stress tests remain outstanding.
- UUID-scoped weather-only membership option, native VEIL POINT/AREA projection with expiry and read-only UI, no local object publishing or PLI on weather-only membership. Other memberships retain receive-only PLI.
- Strict JSON duplicate key/nonfinite number rejection for secure wire frames.

## Missing or unverified
- Chat Profile 1 (including secure identity, trust, signatures, E2EE, durable relay, receipts, account isolation and UI) entirely outstanding; conventional TAK Chat unchanged.
- User FILE upload/send, complete backup/restore integration, orphan reclamation, full resource budgeting, and restart/interruption tests outstanding. The ordinary backup interface has not been updated/certified to cover new external payload files. Full per-transfer incremental-memory target has not been measured.
- Full weather overlay UI with nine product-specific controls, styles and renderer performance testing outstanding. Actual r93 native radar AREA and METAR POINT exchange tested only; no physical receiver or full nine-product validation. Foreign operations in a publisher-only mesh remain a known convergence limitation.
- Actual current Android TAK Rig, XTAK Data Sync, Mesh Chat and XTAK Core interoperability, independent i012 legacy peer, physical server upgrade, browser behavior, full application regression and complete V601–V612 conformance matrix outstanding.
- The bundled installer is not executed on a deployment host. Python 3.11+ is needed. The installer explicitly refuses ordinary installation of this candidate unless TAK_MAP_I013_LAB_ONLY=YES is supplied. This is a deliberate safeguard, not a production upgrade instruction.

## Isolated laboratory testing only
Use a separate VM or test server restored from a verified offline backup. Before any candidate installation, snapshot the whole VM or stop the TAK Map service and back up the complete application tree, /var/lib/tak-map (including both legacy and v3 Mesh journal trees and the new payload files), /etc/tak-map.env, service configuration and any other external state. Protect backups as credentials may be included. Verify restoration before proceeding. Do not use the application backup UI as proof of Mesh payload backup. No automatic protected backup or rollback mechanism is provided by this candidate.

After extracting to a separate directory on the laboratory server, verify SHA256SUMS, then use `sudo env TAK_MAP_I013_LAB_ONLY=YES bash install.sh` only if the lab prerequisites above are met. The flag does not check whether the server is isolated. Do not downgrade in place after accepting new FILE operations; older code cannot read external payload references. Restore the entire pre-upgrade snapshot instead. No production deployment has been performed.

See VALIDATION_I013.md for the measured checks and release gaps.

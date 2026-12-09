# TAK Map 1.5.0-i018

Baseline i017 SHA-256 `cb624a977d9af07af6cf0454eaf8c1313212c1934bf2d70f087e4629cf81ae3b`. Standard installation from a fresh versioned source directory with `sudo ./install.sh`.

## Changes
- Right-align minimize/expand and close controls in the floating Chat header; preserve drag behavior, including collapsed state.
- Remove the former automatic OpenTAKServer deployment default, runtime fallback and installation bootstrap. Retire installer fallback environment entries. Clear only TAK Map-managed OTS host mappings when the saved connection is absent or explicitly empty; preserve configured or unreadable state. Explicit configuration remains supported. Replace personal IPv4 examples with reserved documentation addresses in historical source, docs and tests. No remaining literal RFC1918 IPv4 addresses detected across package bytes; ordinary loopback, bind and protocol addresses retained.
- Retire unsupported conversion controls and APIs; remove their runtime module without deleting stored state. Existing supported memberships and credentials remain unchanged.
- Add account/Mesh-scoped persistent read receipt preference, default on. Turning it off changes only new read receipts; required delivery receipts and local read state remain independent.
- Bound discovery admission per source (32 burst, 8/sec refill, bounded source table) and concurrent inbound source connections (4), in addition to existing global and authenticated session limits. Limit peer ACK metadata to known records.
- Pin the existing journal history for the duration of a v3 reconciliation session; release in finally, clear thread-local snapshot and skip orphan reclamation while any session is active. This is conservative snapshot protection, not implementation of destructive journal compaction.
- Exercise interrupted FILE staging, retry of the same operation and duplicate rejection using simulated frame interruption; existing bounded retry scheduling resumes the sync, with no new wire extension or byte-resume claim.

## Still incomplete
Full Mesh backup/restore, protected identity export/import and full restoration sequence protection; safe journal compaction/pruning; exhaustive interrupted-transfer and per-peer abuse protection; configurable storage quotas; remote account revocation; conventional GeoChat; native editor/deletion scope completion; Cesium object/PLI integration and EUD correlation; FIS-B rendering and publisher-only conformance; native NDM terrain; full application and cross-app normative conformance. Existing unsafe selective restore guard remains. Actual installed-server and Android-device interoperability are not certified. The full i018 plan was not completed.

Install normally with no special flags. Preserve i017 as rollback baseline.

# TAK Map v1.5.0-i010 — receive-only Mesh PLI development candidate

- Adds the TMS-FINAL 4.0 PLI profile to the existing encrypted v3 HELLO. Server advertises only `off` with durable sequence; no self position, browser GPS or synthetic server marker.
- Separate per-Mesh SQLite latest-position registry; authenticated snapshots, per-account display preference, read-only EUD details and 2D overlay. No PLI in object journals or relay.
- Validity: current under 120 seconds; stale at 120; invalid-visible at 300; remove normal marker at 1200, retain last known. Explicit unavailable/off and monotonic timing across sleep; unknown boot-time age hidden until refreshed.
- Scoped replay rejection, bounded persistent admission, sanitized errors, version and installer integration. Existing v3 object wire/model/keys retained.
- Same UID across displayed Meshes is coalesced; native OTS EUD fusion is conservative and only uses identified native EUD layers. Complete Gateway provenance/fusion and 3D overlay are not validated or complete. No separate explicit local-clear UI. No live v4 EUD pair tested; not Full v4 certification. Use isolated test membership until cross-app acceptance passes.

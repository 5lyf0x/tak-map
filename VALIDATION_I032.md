SOURCE ONLY — TAK Map v1.5.0-i032
Baseline: tak-map-v1.5.0-i031.zip
Baseline SHA-256: 39935e4d611b6135215f89984c34a38c10d740779b263f5937f6d6b608f6dca5

Baseline verified. Final focused tests: see final-map.log summary below. New tests: async durable admission/restart/read recovery; actual encrypted TCP priority negotiation and bidirectional read receipt on two local Map transports; independent per-peer ACKs and priority category budget; Chromium mocked delayed send response and concurrent optimistic sends, Enter/Shift+Enter/focus, authoritative row reconciliation. Browser fixture deliberately keeps HTTP send pending and requires the row within 500ms; it is not a measured <100ms latency certification. No full browser push/delta API. Older pages poll every 5s. Legacy FILE failure documented in i030/i029, not retested here. No live Android↔Map authenticated network test, deployed server upgrade or field timing; full v6 and saturation conformance remain open. No special installation flags.

--- final-map.log ---
...................................                                      [100%]
35 passed in 27.67s

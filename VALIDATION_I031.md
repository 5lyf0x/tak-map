SOURCE ONLY — TAK Map v1.5.0-i031
Baseline: tak-map-v1.5.0-i030.zip
Baseline SHA-256: 380a834b3bbdf05d308c361032d0361ce6303fadb3a39e84097ae290250364a7

35 focused pytest passes (32 prior Chat/relay/receipt/browser/verification tests, 3 new callsign tests in separate runs). New tests: idle signed rename, verified fingerprint and history preservation, Clear History/restart, revert, stale ordering including delayed text, forged signature rejection, legacy inventory exclusion, durable deferred metadata and framed reconciliation. Existing i030 legacy FILE test failure is documented and not retested in this run. No complete regression/field install, full secure XTP3, or real browser account-save-to-network test. Account save hook source-reviewed; paused memberships reconcile on next active Chat use. No claim of complete v6 conformance.

SOURCE ONLY — TAK Map v1.5.0-i034
Baseline: tak-map-v1.5.0-i033.zip
Baseline SHA-256: 76a4e6945b07cd4cfba9d92d3a66bde13f18f8ff2e03c900fa588e3866309a2d

..............                                                           [100%]
14 passed in 26.30s

Focused final suite: 14 passed, including actual scoped read HTTP handler fixture, direct/group receipt separation, legacy single-ID and missing/invalid visibility marker rejection, startup-collapsed floating panel, no Chat button inside Mesh Sync card, private/group delivery while collapsed, collapse during visible dwell, expand and read, header drag, top-edge vertical resize, restore height, historical paging, verification, send burst, and sender sequence ordering. Browser API fixtures are mocked, not a deployed authenticated server. Backend route test exercises actual Accounts/Relay and handler with synthetic auth wrapper. Python AST and shell/JS syntax passed. Broader regression command reached completion progress dots but timed out before full report; not counted. Its old header fixture assumed a third close button; updated test passes in final focused suite.
The inherited PLI browser fixture failed at its removed-status text assertion on both the exact i033 baseline and i034; the new single-line label assertion passed before that inherited failure. No broad PLI, FILE or complete interoperability certification. Actual live premature-read cause is not proven; a correctly authorized different browser session may read, and valid previous receipts are not reversed. Scope guard and diagnostics added. No installed server or physical-device testing here. Geometry stored using existing account/Mesh preference API; initial collapsed choice is intentional. No protocol changes; XTAK Mesh Sync D5.23 and TAK Rig unchanged.

# i045 validation record

Baseline: TAK Map i044 ZIP SHA-256 f48edc4d64a5e59069fdab5823e6f0c7e1e2072aa9af4e5d34bf37cfe478e705, verified before source modifications.

- Standing i044 interaction suite completed with exit 0: 36 pytest passes, one optional real-Leaflet skip; 39 numerical checks (including 8 checks reported as a group). Includes Icon Registry, canonical geometry, altitude, color picker, point relocation/layout, Terrain Overlook, runtime routes, and inherited map interaction fixtures.
- Four new i045 tests passed: isolated persistent account settings and revision conflicts; authorization and mutation API fixture; Chromium five-tab settings modal, color dialog, save/cancel/restore and display conversion; Local Data/Token Mesh altitude editor fixtures and Token Mesh details with unchanged canonical altitude.
- After final small runtime formatting and window edits, targeted run completed exit 0 (six tests passed), covering new i045 tests, all 47 runtime asset routes and chat window regression. The complete inherited suite was run before those last edits, not repeated on the exact archive.
- 15 changed JavaScript units (including extracted Mesh script and changed deferred scripts) checked with Node; changed Python source parsed successfully; installer and validation entry point passed bash syntax checks. Inherited Python escape sequence warnings remain.
- Tests use browser fixtures and simulated authentication/transport; no actual production install, OTS login, complete live map startup or full 2D/Cesium rendering was performed. See RELEASE_NOTES_I045.md for known integration limits.

Permanent test entry point: `bash scripts/validate_interactions_i045.sh`.

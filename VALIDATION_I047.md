# TAK Map i047 validation

Baseline: verified i046 archive, SHA-256 `469fba4e6c0288689d5b779ff3c1f3dc67c961b0fc46d0ba1da83bfbcfdf3ae0`. Baseline archive unchanged.

## Executed checks

- Standing inherited i046 interaction script completed with exit code 0: 43 pytest cases passed, one optional case skipped, and 38 printed numerical/check groups passed. This run overlapped staged source changes; it was not a single uninterrupted final-tree run.
- New i047 Chromium/backend tests: two passed. The asynchronous engine adapter checked animation option, cursor anchor, rapid input serialization, limits, native pinch passthrough and unchanged existing tile DOM. The production registry save API was exercised for Peaks, Viewshed and Line of Sight, then the actual multipart importer and native local edit API were exercised against temporary storage. The saved feature was read back, canonical icon aliases checked, edited custom icon output checked in the 2D icon HTML and 3D billboard resolver, deliberately stale aliases exercised, and retry idempotence checked. The same round trip was exercised with a legacy Terrain Overlook source record. Shipped replacement icon bytes matched the registry SHA-256.
- Final targeted rerun: three passed (47 actual runtime routes with simulated authentication, legacy Overlook retry, mandatory Icon Registry DOM/selection regression). These are not double-counted in the inherited totals.
- Changed JS, embedded Mesh script, Python AST, installer/new test script syntax and deferred manifest version/count (105) checked.
- New standing entry point: `bash scripts/validate_interactions_i047.sh`.

## Boundaries

The async zoom test uses a deterministic adapter, not a full live Leaflet tile engine. Actual animation smoothness, tile loading continuity, physical wheel hardware, live Cesium zoom and deployment need field verification. 3D retains native normalized wheel input; no new camera animation algorithm was added. The icon tests exercise real saved catalog and renderer functions with browser fixtures, not a running full map or cross-device Mesh. Mesh-only icon editing was not independently exercised end-to-end; it retains the existing edit/refresh flow. New tests cover custom registry icon replacement; all other MIL symbol permutations and cancellation were not independently exhaustively tested. The complete historical legacy validation script was not run. No installation on user hardware performed.

# TAK Map v1.5.0-i041 — validation

## Baseline
Original i040 source ZIP SHA-256: `2d37f37faad972a3566c929cec6a78201555c0be6aebb32e322102db3766c920`. ZIP CRC and all 6,468 manifest entries verified before staging.

## Automated checks
Final standing interaction runner exited 0: 21 browser/backend tests passed, 1 optional real-Leaflet test skipped, and 31 numerical checks passed (12 new, 19 inherited). Groups: i041 browser tests 4; i040 drawing tests 2 and 1 skipped; icon registry 1; existing interaction suite 8; terrain Overlook browser suite 3; Mesh projection, native NDM and point-save tests 3. The numerical checks include native-grid peak detection over 261,000 samples, plateau merging across bands, all eight separation values, missing data, obstruction, exhaustive small-grid comparison, progressive search and full 25-mile radius. The inherited numerical checks include the previous terrain kernel, retained for compatibility testing rather than the active Peaks mode.

Python AST/backend import, version and runtime asset registration, assembled HTML script references, Node syntax, deferred manifest version/count and changed deferred script syntax, and Bash syntax checks passed. The legacy startup fallback cancellation guard was syntax-checked; this fallback is not specifically exercised by the browser suite. The inherited Python invalid-escape warnings and unavailable system MIL-STD icon catalog warning were observed in the isolated environment.

## Limitations
- Browser tests use Chromium mouse events with deterministic Leaflet/Cesium adapters. Optional real-Leaflet test skipped; live map engines, deployed 3D overlay, actual streamed elevation and imported DEM interoperability and real peer/field behavior are not verified. Full historical regression suite and real installation not performed.
- Viewshed optimization is an estimate, not a certified global maximum. It uses a shared bounded raster (approximately 375 cells along the longest dimension, plus padding); this can be coarser than the source elevation grid. Small candidate grids are exhaustively evaluated at the analysis resolution. Terrain-only visibility incorporates curvature but not vegetation, buildings or atmospheric refraction. Missing terrain is reported/excluded conservatively, not fabricated; coarse or incomplete coverage can change the best viewpoint.
- Peaks retains native independent sample spacing with cross-band summit handling and conservative coverage checks. The existing 50 km shape-dimension restriction remains. The standalone Viewshed tool remains unchanged.
- Escape clears unsaved geometry and pending save dialogs; it does not undo an explicitly committed upload already in flight. Existing malformed records are not automatically deleted.
- No new mandatory external service, data reset or protocol change. Existing upgrade behavior retained; real upgrade not executed here.

Final ZIP CRC, source parity, manifest, executable permissions, fresh extraction and baseline checksum are checked separately in the external validation report.

# TAK Map 1.5.0-i040 — Drawing gesture ownership

Source-only upgrade from i039. No data migration, configuration change, protocol change or new runtime dependency.

## Fix
- A capture-phase gesture controller owns drag-based circle, ellipse, rectangle, square and freehand drawing. Existing marker drag handlers, map dragging, competing legacy drawing handlers and camera gestures cannot consume the same drawing press/move/release. The active drawing cursor is a crosshair. Normal marker dragging/selection is restored when drawing ends; the i039 chooser and active-tool click routing remain unchanged.
- When starting on a Leaflet marker icon, the exact marker anchor is resolved from the map's registered event target, not the screen pixel within the icon. In Terrain Mode the controller uses the picked point/billboard entity's position when available and otherwise uses the globe intersection. A missing globe intersection does not overwrite the last valid radius endpoint.
- Circle center remains fixed during live radius adjustment. Completed circles/ellipses/rectangles/squares retain their preview until save, clear, cancel or another intentional drawing gesture. A click without dragging or interrupted gesture restores the previous draft. Pointer capture and window release handling allow finishing outside the map. The existing freehand completion workflow opens on release. Polygon remains click-to-add.
- Save through the existing Local Data workflow; calculate the circle radius from the same geographic endpoint used in its preview. Remove the legacy pixel-rounding operation that could alter that endpoint. The normal shape save dialog and publishing workflow are unchanged. In 3D, an isolated temporary Cesium data source renders the draft, cleans up when cleared and does not mutate saved objects.

## Regression coverage
Run `bash scripts/validate_interactions_i040.sh` to exercise the new Chromium DOM pointer-gesture tests and the complete standing i039 focused runner. The new tests use the actual shipped gesture handler, geodesic functions and deferred shape-save workflow with deterministic map-engine adapters. An opt-in real Leaflet test uses a local Leaflet 1.9.4 JavaScript file (`TAK_MAP_TEST_LEAFLET_JS=/path/to/leaflet.js`); it skips if unavailable. See the validation report for actual test outcomes and limitations.

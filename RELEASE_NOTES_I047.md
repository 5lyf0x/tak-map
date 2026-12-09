# TAK Map 1.5.0-i047

## Wheel zoom
Single Step now calls Leaflet's native animated zoom path instead of requesting an immediate redraw. Rapid wheel inputs are queued and applied as discrete, cursor-anchored steps after each zoom transition. Existing zoom bounds, variable input mode, control exclusions and pinch passthrough are retained. Terrain Mode continues to use the existing normalized native Cesium wheel input; no synthetic camera reset was added.

## Terrain Overlook points and symbol editing
All three analysis modes save ordinary Local Data points using the standard point-tool properties and the approved Default/Hiking/mountain.png registry icon. The analysis description is retained in Remarks. A non-rendering retry identifier remains for idempotent uploads, including previously saved Overlook points. No bulk rewrite of existing points is performed.

Explicit point symbol edits synchronize canonical icon aliases, remove stale imported symbol overrides, return the saved feature from verified catalog readback, and refresh the existing map and details display. The 3D object fingerprint includes symbol identity. Existing coordinates, identity, remarks and Mesh scope rules are retained. No schema migration, configuration reset or new external dependency.

See VALIDATION_I047.md for executed tests and limitations.

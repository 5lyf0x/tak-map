# TAK Map v1.5.0-i037

Baseline: verified `tak-map-v1.5.0-i036.zip`, SHA-256 `d9e0a421bdc3f923da4e20aaf0e78fb6e0a68c073be6cca0f1556ad108d6f73f`.

## Terrain Overlook
- Mountain toolbar button above Terrain. Compact 340 px non-modal draggable window; remembered position, slope and radius; collapsible settings/results.
- Select an existing visible enclosed local or Token Mesh shape. Choose slope 2/5/10/15 degrees and radius 25/50/100 ft (5 degrees and 50 ft defaults).
- Prefer NDM data, then imported DEM tiles, then streamed Esri terrain where needed. Do not substitute an ellipsoid or zero for unavailable elevation. Use same NDM sampler and local decoded DEM tile store as Terrain mode, and Cesium ArcGIS terrain provider for streamed sampling. Use per-source resolution for independent neighborhood spacing. Do not cross dataset boundaries for slope or prominence. Unknown vertical datums may affect rankings. NDM samples are interpolated on a resolution-aware geographic lattice, not an exhaustive scan of original raster-cell centers. Streamed resolution is conservatively at least 30 m and its native accuracy is not certified.
- Bounded analysis worker; maximum 120,000 lattice cells, 50 km extent per dimension, and 25 million neighborhood operations. If a shape exceeds limits, require a smaller shape; do not silently coarsen the lattice. Radius increases when independent sampling requires it. Zero to five results based on neighborhood slope and prominence, without padding. Boundary/NoData exclusions, partial coverage notices, and cancellation. Results are not a viewshed or guarantee of accessibility, line of sight, or suitability.
- Temporary deep red ranked triangular markers; select without panning. Crosshair explicitly centers. Save selected points after optional renaming (Terrain Overlook 01–05). The standard Default/Hiking/mountain.png icon uses CoT type a-u-G. Local Data only; no automatic Mesh publication. Saved notes retain elevation, slope, radius, provenance and prominence. Repeated requests with the same analysis-save identity do not duplicate markers.

## Map input priority
- Shared map-event routing forwards active marker, drawing, route, coordinate and measurement tool clicks before layer selection; it also suppresses normal object selection while area-selection or offline-area drawing modes are active. Terrain Overlook intentionally selects an enclosed shape. Normal object selection resumes when the tool is inactive.
- For 3D, pick the terrain surface for the existing map-tool click handlers; suppress normal Mesh selection while active. Full 3D drag/freehand preview and deployed camera interaction have not been verified. Existing shape edit handles and selection tools retain their own dedicated handlers.

## TAK Icon Registry
- Fixed 128 px auto rows and one grid scroll container; the old v384/v385/v386 deferred layout writers no longer modify the modern registry. Invalidate cached core/deferred runtime URLs on upgrade. Added permanent rendered-browser geometry and interaction tests.

## Upgrade
Preserve existing Local Data, configuration, chat history, Mesh memberships, credentials and baselines. Install into the existing deployment using the supplied installer. No database reset, new migration requirement, or protocol changes. See validation report for test limits.

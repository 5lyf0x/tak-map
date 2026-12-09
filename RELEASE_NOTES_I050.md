# TAK Map v1.5.0-i050 — candidate

- Integrates the i049 Terrain Analysis viewport hotfix v2 into the source. Limits panel width and height to the map, including the theme's important height rule; keeps header/footer visible in tested layouts.
- Adds Elevation Analysis immediately after Elevation Profile. Uses offline NDM/local elevation sampling; automatic/manual scale, continuous gradient/discrete bands, opacity, elevation legend, min/max/mean/difference, resolution and sample coverage. No elevation distribution. 2D hover reads the nearest displayed sample. Missing samples remain transparent. Elevation bands limited to 64; raster limited to two million samples and 8192 per axis. Manual out-of-range elevations use endpoint colors. Mixed vertical datums may affect comparisons. Raster boundary is sampled, not a precise vector clip.
- Adds a graphical Slope Analysis legend synchronized to the existing absolute color ramp, with degree or percent-grade labels. The threshold changes threshold statistics, not the fixed color scale.
- Rounds converted numeric input display to three decimal places while retaining canonical internal units. Adds unit-aware elevation settings and statistics. The existing RF and Elevation Profile result text is not guaranteed to reformat on a unit preference change until analysis is rerun.
- Updates five LTU radio entries with sourced maximum conducted TX and gain; remaining unknown specifications require manual input. No invented manufacturer values. Existing 110 identities retained. Only the prior four radio profiles have all seven defaults. General temporary object persistence beyond Range Rings remains unimplemented; private Range Rings persistence unchanged.
- Advances package/backend/runtime cache markers to i050. No dependency change, no data migration, no change to other products.

## RF reference sources
- https://techspecs.ui.com/uisp/wireless/ltu-pro
- https://techspecs.ui.com/uisp/wireless/ltu-lr
- https://techspecs.ui.com/uisp/wireless/ltu-xr
- https://techspecs.ui.com/uisp/wireless/ltu-instant
- https://techspecs.ui.com/uisp/wireless/ltu-lite-us

## Limitations
Candidate: RF profile completion, general temporary-object persistence and exhaustive unit audit remain open. Live 3D rendering, hover in 3D, full map-engine raster georeferencing and deployed server behavior have not been verified. The full inherited regression run timed out; the mandatory registry and focused Terrain Analysis runs completed separately. See validation report.

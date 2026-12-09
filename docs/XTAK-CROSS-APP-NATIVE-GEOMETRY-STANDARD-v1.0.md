# XTAK cross-app native geometry standard — implementation notes v1.0
Reference: frozen XTAK C1 MeshHost r2c6 host JAR, DrawingCircleImporter, DrawingEllipseImporter, DrawingEllipse exporter, DrawingShapeImporter and native Ellipse implementation. Scope: interoperable CoT creation, parsing and edited revisions; original verified journal bytes are never rewritten merely for rendering.

## Verified reference rules
- `u-d-c-c`: equal major/minor axes with zero-modulo-360 bearing are circle radius values in metres. Other valid elliptical instances route through the host ellipse importer.
- `u-d-c-e`: major/minor are full diameters in metres. Internal geometry uses radii, therefore divide by two on decode and multiply by two on encode. Angle is geographic bearing clockwise from north; east-counterclockwise internal angle is 90 minus bearing modulo 360. `swapAxis` swaps axes and adjusts bearing by minus 90 degrees. Canonical new output sorts major >= minor with equivalent 90-degree axis correction and no swap flag.
- Use event point for center; preserve UID, name, geographic coordinates and styling. Ellipse perimeter is derived, not authoritative.
- `u-d-r`: four unique corner links; native XTAK importer skips corner links carrying relation metadata. New output uses plain point links without relation/type. Local projection may normalize old compatible corner links without altering verified payload bytes.
- `u-d-f`: native DrawingShape representation; closed polygons include closing vertex, while open geometry must not acquire a closing link. Historical `u-d-p` recognized by compatible readers; preserve original data.
- Preserve existing native point, route and line formats unless their exact host contracts are verified. Do not infer compatibility merely from a type prefix.
- Existing pre-standard equal/unequal ellipse values with no source discriminator can be ambiguous; do not silently rewrite or republish historical operations. New/authorized geometry edits use canonical semantics.
- Match ARGB stroke/fill details and existing ABGR KML style representation when supported. Do not invent unsupported host style features.

## Acceptance tests
For each supported geometry: create, receive, edit, remove, restore across XTAK, TAK Map and TAK Rig in both directions, using actual host-created fixtures and exact native coordinates/style. Compare center, dimensions, bearing modulo symmetry, vertices/closure, UID and labels. Check conventional CoT as well as Token Mesh; verify no duplicate publication, preserved journal hashes, and truthful unsupported projections. These are required future device/interoperability gates, not results of this release. The current source tests cover selected circle/ellipse/rectangle/polygon codecs and provider regressions, not every directional case or the complete host UI.

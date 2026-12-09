# TAK Map v1.5.0-i039

Baseline: i038, SHA-256 `9fdd54dc62e068ed948cc8a52723216c1deb541b2976f0b6df22dd8de3cca5dc`.

## Overlapping object selection
- A compact chooser enumerates visible intersecting selectable objects, including transparent shape interiors, with object names, available symbols, type, and source. Deduplicates Local Data / Token Mesh representations by identity. Single selections retain the direct properties workflow. No automatic map centering.
- 2D layer hit testing and 3D picked entities plus ground-coordinate containment. Hover/focus highlights available object geometry. Outside click, Escape, and window resize dismiss the chooser. Placement/drawing tools retain priority; Terrain Overlook accepts enclosed eligible shapes only.

## Circle Properties
- Radius, area and circumference occupy one compact measurement row; the radius input and unit selector share one line. Meters, kilometers, feet and miles control all three units, including squared area. Last chosen units are remembered locally in the browser.
- Valid numeric input updates measurements and temporary map geometry immediately. Empty/invalid input shows dashes, disables Save Changes, and retains the last valid preview. Units convert without changing the canonical physical size. Cancel/close removes temporary geometry; changes are committed only on Save Changes.
- Native circle radius is persisted in meters (0.01–10,000,000 m, existing native codec range), with unchanged center/identity, updated native CoT and perimeter, and associated Mesh revision updates. Existing permission/revision checks retained. Newer legacy geometry edits supersede an earlier radius override. No protocol or database migration.

## Chat
- Header and blank footer area between Send and Read Receipts can drag the panel. Both are constrained to the visible map viewport beneath the status/header area; controls remain separate. Fit restored positions and dimensions, resize, sidebar changes, minimized state, and active terrain viewport; preserve top-edge, bottom-anchored resizing. Extremely small map viewports use internal scrolling.

## Installation and scope
Standard in-place upgrade; source ZIP only. Existing configuration, saved objects, Mesh membership and Chat persistence use the existing upgrade path. No reset required. See VALIDATION_I039.md for actual tests and unverified deployment paths.

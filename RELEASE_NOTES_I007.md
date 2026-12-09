# TAK Map v1.5.0-i007 — Mesh Sync object editing development candidate

Exact baseline: `tak-map-v1.5.0-i006.zip`, SHA-256 `ba0618cf2c1973130e99a4e540a362444acebba01823f080ccaa7c2708dbb802`.

- Native property codec and 2D Mesh projections preserve circle KML/CoT colors, fill alpha, stroke weights and supported line styles. Points expose selected symbol, name, GPS, HAE, speed/heading if present, status and remarks. Shapes expose geometry measurements and appropriate styling. Route Details includes Driving, Walking, Watercraft, Flying, Swimming; Infil/Exfil; Primary/Secondary/Tertiary; start/end coordinates.
- GPS Copy controls for point positions, shape centers and route endpoints. Existing local objects can access Properties from Local Data selection. Explicit saves patch existing live Mesh revisions with revision checks, preserving UID and unrelated XML fields; local edits are durable. Scoped deletion supports local suppression and shared tombstones.
- Register authenticated incoming sessions in peer inventory, bounded rotating unicast discovery and discovery diagnostics. Peer status distinguishes discovered and authenticated peers.
- Larger Mesh enrollment + button; narrower modal; spaced equal buttons; Join by Code, Copy Code, Save QR; journal retains infinite scrolling.
- Basemap list preserves scroll offset and offline alphabetical grouping. Offline layers compose above online layers; last-enabled offline layer is highest. 3D imagery stack uses the same ordering when rebuilt.

## Limitations
Development candidate, not production-validated. Explicit Properties saves are the supported synchronized editing path; inherited local editors and automatic publication of every legacy edit are not fully unified. 2D Mesh shape properties are implemented; full native 3D object projection and exact Cesium equivalents of all Leaflet blend modes remain incomplete. Measurements are approximate geometry-derived values in metric units. XTAK and TAK Rig live bidirectional field compatibility, status/icon rendering, all geometry variants, VPN discovery and deployed installation still require operator testing. Full legacy migration and file transfer are deferred; emergency icon registry mappings are unchanged. Multi-membership changes span separate databases and are not globally atomic. Back up deployed data and use an isolated test instance first.

## Install
Extract into a fresh versioned directory; keep i006 archive and back up installed state before upgrading. No XTAK or TAK Rig rebuild or GitHub update required by this package.

```bash
cd ~/Downloads
unzip -o tak-map-v1.5.0-i007.zip -d tak-map-v1.5.0-i007
cd tak-map-v1.5.0-i007
sudo ./install.sh
```

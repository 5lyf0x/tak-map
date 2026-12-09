# TAK Map 1.5.0-i006 — development candidate

Baseline: exact original i005 ZIP, SHA-256 550c243c3c96f8cd05efe03a43d718f209339b045c6ac937e5fab1ce6c369244. Original archive unchanged.

## Implemented
- Isolated server-side v3 membership stores, strict XTM1 model marker, scoped keys, shared UDP/TCP dispatch, existing authenticated XMS2/XTP3 wire, multiple memberships, per-membership controls and preserved legacy store.
- Mesh card with separate memberships and six controls; scoped journal with 20-row cursor batches, search and retained payload metadata. Actual registered marker artwork when resolvable, explicit unavailable indicator otherwise; geometry-specific icons.
- Native point serialization and direct Mesh publication; explicit existing Local Data SEND to selected Meshes; Mesh-projected objects and explicit single-Mesh removal (including while paused). No implicit TAK Server forwarding.
- Point-tool click binding repair, registry image sizing/loading and selection dismissal changes.
- Current View bounds without an orange rectangle, explicit offline preview cleanup and noninteractive selection rectangle.
- Offline basemap sidebar ordering (online first; offline natural alphabetical; rendering state independent).

## Not release-complete
This is a development candidate, not a production-ready complete v3 upgrade. Actual XTAK D5.2 and TAK Rig vc297 device interoperability has not been tested. Native automatic edit publication, integrated local/one-or-more-Mesh deletion scope dialog, persistent local-only deletion suppression, complete legacy content conversion/recovery, file transfer workflows, and full native geometry/3D projection parity are unfinished. Full Point Dropper workflow and exact historical artwork rendering have not been field verified. Existing legacy enrollment remains isolated/inactive, with explicit leave; no automatic conversion. Do not use for operational synchronization until those gaps are closed. Preserve a backup of existing server state and the i005 ZIP; test on an isolated instance.

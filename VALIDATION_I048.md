# TAK Map i048 source candidate validation

Baseline archive SHA-256: `ba50acd3a24f101324d31ae95c6de7e39807165300ae791cc2f462ee6c8063f1` (i047, unchanged).

## Executed checks
- Initial targeted pytest batch: 14 passed, three failed on pre-i048 title/selector assumptions. Updated tests for intended UI and retained previously selected enclosed shape when switching between compatible modes. Rerun (i043, i046, i048 range rings, mandatory Icon Registry): 15 passed. Initial i047 animated zoom and icon round-trip tests and prior Terrain Overlook UI tests passed.
- New offline browser fixture: one passed, exercises three new modes, shape/point selection, catalog count, no external network requests. Existing standalone range-ring browser fixture passed, including temporary persistence and targeted clear. New native backend test expanded and rerun: one passed, exercises local save, retry, stale revision rejection, CoT serialization, real Mesh store publication, shared local edit and Mesh edit.
- Tests use synthetic elevation, fixture maps and a temporary real catalog/Mesh store. Not a live map field test. Full legacy/inherited interaction suite not rerun; targeted checks were run while developing, not one uninterrupted final-tree run.

## Known limitations
- RF catalog includes 110 model identities and limited confirmed specs, not 110 complete individually validated engineering profiles. Most devices require manual entry. RF calculations are idealized and exclude terrain diffraction losses, detailed radiation patterns, vegetation/buildings and real MCS throughput; clearance is sampled. Not a guarantee of connectivity. New slope analysis is a sampled statistical summary, not a fully styled terrain heatmap. Elevation chart lacks numbered map vertices. No independently verified native range-ring 3D field render, live network synchronization, cross-app round trip, or full native UI save/delete interaction test. Other apps are unchanged. Native visibility is session-specific. Package is a candidate, not a complete fulfillment of all planned refinements.
- Source-level checks and package checksum are recorded in external validation sidecar. No installation, user data, or GitHub repository changes.

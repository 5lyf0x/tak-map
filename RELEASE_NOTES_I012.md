# TAK Map 1.5.0-i012

Baseline: i011. UI-only changes; no Mesh wire, journal, PLI or storage changes.

- Restore native local/POI/custom point icon dimensions and anchors to their pre-enlargement values (36×40 standard, 40×40 custom); remove the native enlargement CSS. Keep 46.8×46.8 (30% over 36) for Mesh MIL-STD-2525C-path markers; ordinary custom Mesh marker containers are 36×36.
- Double the Mesh Object Details point symbol preview (32 to 64 px) without changing map icons.
- Remove type, journal/revision metadata, raw symbol, point status/color/line-style rows from selection details. Preserve UID, Mesh, coordinates, applicable measurements and remarks; round height only for display. Add coordinate copy and equal-width EDIT/DELETE with padding; DELETE uses existing scoped confirmation flow (local hiding by default; shared deletion only when selected).
- Show stroke and fill swatches with actual opacity; omit fill on open lines; title-case line-style display. Keep geometry and stored precision unchanged.
- Remove raw symbol code and MIL-STD-2525C Type field in the Mesh Point Properties editor; keep preview and icon registry selection.

Development candidate. Refer to VALIDATION_I012.md; live deployment and actual 3D rendering not tested. All previous PLI/Gateway limitations remain.

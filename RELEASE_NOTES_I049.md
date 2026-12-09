# TAK Map 1.5.0-i049 — development candidate

Baseline: unchanged 1.5.0-i048 full-source archive. Existing deployed private Range Rings hotfix storage and API names are retained.

- Point marker size in User Settings → Map (50/75/100/125/150%); per-account preferences and local/Mesh point rendering changes, independent of EUD size.
- Integrate private Range Rings persistence, selection, deduplication, editing and promotion hotfix; preserve existing private rings.
- Shared dark numeric steppers for recognized dialogs and floating panels; preserve native input and step behavior.
- Terrain Analysis modal viewport and scrolling changes; RF target list and controls remain accessible. Custom searchable inline radio/antenna menus with up to 12 rows in a scrolling list.
- Equipment names/aliases improved; selected profile values autofill when available. Catalog retains 110 entries; only four currently contain all seven RF default parameters, with one additional radio missing sensitivity. Other entries are incomplete. Planning estimates are distinguished from published data; maximum radio TX is not a regulatory authorization or a guarantee of achievable range.
- Live directional and omnidirectional antenna geometry for selected endpoints; not a propagation footprint. RF inputs use account altitude/distance units; other analysis displays improved.
- Add geographic slope raster and numbered profile vertex overlays for 2D/3D engines.

Unfinished: exhaustive 110-entry specification research, general server persistence for temporary object types other than Range Rings, exhaustive all-modal stepper and unit conversion audits, live 3D/physical deployment and full historical regression suite. Do not classify this candidate as a completed validated release. No changes to other apps or Token Mesh protocol.

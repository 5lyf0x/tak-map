# i020 validation

Baseline i019 SHA-256 8aa1d1ad2004d8b6b2d29abfbc37e0c55b92d3840c28391a50a3cfe1ee7d43eb; archive CRC and 6,342 baseline manifest checks passed.
- 68 focused inherited unittest executions passed before the final drawing asset/cache changes; 13 large-file test executions passed including 536,870,912-byte encrypted transfer (SHA-256 c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908). Counts are executions, not unique normative test IDs.
- 2 new tests passed: actual API handler with real temporary Mesh stores for explicit shared point publication, duplicate prevention, weather rejection and stale source rejection; Node tests for equal geodesic radius at three latitudes, independent colors, zero fill, PLI recovery and expiry, and checks of active deferred drawing wiring.
- 10 backup regression tests passed; 2 package address/installer tests passed.
- Changed JS, deferred drawing scripts, Python AST and Bash installer syntax checked. Inherited Python invalid-escape warnings remain.
- No live browser full UI interaction, actual server upgrade or Android interoperability tested. The new tests do not prove all native shape edits or full end-to-end visual color persistence. See release notes for unfinished carryovers.

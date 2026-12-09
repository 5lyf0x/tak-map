# TAK Map i046 validation

Source build from verified TAK Map i045 ZIP and SHA-256 sidecar. No in-place edits to the rollback baseline. The package retains the existing installer and persistent settings/data paths.

## Executed validation

- Inherited interaction suite: 40 test cases passed across the executed groups, one optional case skipped. The first inherited run stopped at an assertion expecting the prior shape-name button label; the requested permanent `Select Shape` label and separate selected-name display are now asserted by the two affected fixtures. The failed group and remaining groups passed on rerun. The inherited suite was run in segments, not a single uninterrupted post-change run.
- New i046: three Chromium/Python test cases passed (account persistence and wheel normalization, end-to-end selection/UI/worker with deterministic provider and map adapters, and production tooltip CSS + 3D overlap-selection + narrow layout). Six numerical LOS check groups passed.
- Final targeted run: five cases passed, covering the two new initial Chromium tests, all authenticated runtime routes, prior covered-point analysis, and pan/3D selection behavior. Production CSS/3D overlap test passed separately. These overlap the counts above, and are not counted twice.
- Release identity, login/runtime cache URLs and 105-script deferred manifest checked. Changed JavaScript syntax and installer/new test-script shell syntax passed.
- Mandatory Icon Registry browser test passed. The existing numerical terrain/altitude checks passed in the inherited run. The runtime-route test verifies the 47 installed local JS/CSS assets using the real backend handlers and simulated authentication.

## Limitations

No real Windows wheel hardware, full live Leaflet/Cesium map installation, NDM field dataset, cross-device Mesh deployment or real RF relay link was tested. 3D uses normalized input to the existing camera controller; the engine may combine events. Physical wheel detents are inferred from browser deltas. The visual design follows the approved concept but exact pixel equivalence to the preview was not independently established. Terrain-only visibility and progressive optimization are sampled estimates; no RF/Fresnel model or guaranteed global maximum. The complete historical legacy package test script was not executed; the standing interaction suite was used. See release notes for details.

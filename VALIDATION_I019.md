# TAK Map i019 validation

Baseline i018 ZIP SHA-256: 958eb20673938e39b67b7a47d03490c096b7457c2836dea2a2711cca1a4b23f2; 6,336 manifest entries verified.
Frozen v6 document SHA-256: 9559de1cc9f210d2dc50a2b23432a013eecb68f0ff4937e0664ed1975e8dd4cd; unchanged.

- PASS: 72 focused unittest executions (Mesh journals/wire, v6, Chat codec/account/relay, i014–i019 regressions, Java vectors, Chromium Chat fixture, native SQLite NDM synthetic fixture). Includes 9 new i019 cases and extended NDM tile coverage. Existing restore test updated to require explicit full-Mesh restoration confirmation instead of blanket rejection. Repeated inherited tests may be counted in executions.
- PASS: 13 large-file test executions, including actual 536,870,912-byte API upload and encrypted loopback; verified SHA-256 c047731a3c134f3d34286d608e9c173027d50f43ab9d2064f3c360939977e908.
- PASS: 10 backup regression pytest executions (unrelated plugin autoload disabled).
- PASS: restore atomic exchange, failure-before-exchange, credential/FILE retention, PLI withdrawal ordering, new sending origin, protected identity scope/password/lineage, compaction pinning, Chat limits/history, GeoChat fragmentation/scope, grant revocation/expiry, wind decoder and native point delta tests.
- PASS: root Python AST, changed JavaScript and inline Mesh JavaScript syntax, installer Bash syntax, application import and runtime release identity. Host import reported missing installed MIL-STD catalog (expected on non-installed host); inherited Python escape SyntaxWarnings remain.
- NOT RUN: physical device testing, actual server install/upgrade, live systemd restore, live conventional TAK/remote auth, actual Android interoperability, complete 3D UI, real NDM datasets, full numbered v6/PLI/Chat acceptance matrix and independent security review. No field conformance claim.
- See RELEASE_NOTES_I019.md for source limitations; this report does not equate a passed host-side suite with every requirement being complete.

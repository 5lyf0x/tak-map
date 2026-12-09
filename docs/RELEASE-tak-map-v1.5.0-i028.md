SOURCE PACKAGE ONLY — no APK or device conformance claim.
TAK Map i028 — Chat interoperability source release
Implemented: compact side-by-side Mission > ALL MEMBERS/callsign selectors; removed redundant conversation tabs, preserved conventional chat switching, floating window, send/read controls and account isolation. Existing group conversation ID m:<mesh UUID> unchanged. Bounded per-peer/page known-record acknowledgment replay; same-instance discovery chat hint retention when PLI HELLO omits hint; scoped phase error reporting, existing periodic retry. No new wire messages. Preserved existing geometry, FILE and PLI paths.
Tests: 8 relay/actual Python Mission tests, 4 account tests, 1 Chromium mocked API layout/history test, 2 geometry tests. Actual XTAK D5.20 Java relay/store vs updated Map Python phase over desktop loopback frame adapter passed both roles, group/private ciphertext/receipt durability and idempotent local replay. Rig vc308 Java relay/store also passed both roles in separate fixture (see Rig report). Node syntax and installer syntax passed. These are not full cross-app XTP3 sessions or physical-device results; live reason for the reported missing message not established. No XTAK changes. XTAK provider Chat availability depends on its existing consumer participation lease; verify active Mesh Chat provider during field test.
Outstanding: XTAK 2 GiB Chat attachment extension (not advertised), all-six full authenticated cross-app live tests, full CSS01–CSS22, complete per-peer work/recovery audit and other inherited outstanding issues. No claim of complete v6 compliance.

Baseline SHA-256: 80ab9f4fbd24f6bbc74fce8351edb1be1baece2c7b65a1c74aa37746f021fa6f

--- map028-15.log ---
........
----------------------------------------------------------------------
Ran 8 tests in 2.494s

OK

--- map028-16.log ---
....
----------------------------------------------------------------------
Ran 4 tests in 0.435s

OK

--- map028-browser.log ---
.
----------------------------------------------------------------------
Ran 1 test in 1.308s

OK

--- map028-geometry.log ---
..                                                                       [100%]
2 passed in 0.07s

--- map028-xtak.log ---
PASS: actual TAK Map Relay and Java Chat phase/store in both roles; exact signed group/DM/receipt records persist after reopen
PASS: actual provider store idempotent request recovery and changed-digest rejection after reopening
PASS: TAK Map codec generated and decrypted recipient-specific private ciphertext; Java provider retained exact ciphertext

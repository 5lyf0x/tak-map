# TAK Map v1.5.0-i005 — Offline Validation

**Baseline:** exact i004 ZIP with SHA-256 `bcd5174dd001176e004ed28cd6c1d392d0b3ce87f091dba3e8ca1f7c64d69ce8`, CRC verified. Staged account-header patch applies cleanly on the i004 source. The resulting release is a complete independent source installation ZIP, not a delta.

## Checked

- Real application module import completes with `TAK_MAP_ITERATION=i005` and config version `1.5.0-i005`. The assembled HTML includes one Mesh card and one account no-flash guard/controller.
- `scripts/test_mesh_i005.py`: real Handler route/wrapper simulation (local + OTS modeled ordinary users with no Dashboard login, original and i662 operations, TAK Map auth 401, HTTPS 403, forced-password-change 428, JSON/Origin restrictions, enrollment/confirmation protection).
- `scripts/test_account_header_i005_browser.py`: assembled account-header style/controller, delayed current-session lookup, legacy competing text mutations, 401/empty session, retained menu controls.
- `scripts/test_release_i664_mesh_browser.py`: Mesh UI layout/collapse/pause/resume under i005 confirmation flow.
- Existing `tests/test_token_mesh_i660.py`: invite, journal, restart, leave and transport data structure protections.
- Inherited i003 offline tile engine requests, TMS/XYZ, resume, authenticated responses, concurrency and browser panning. i004 missing-module installer verification. i512 login and account menu browser tests.
- Python compile, Bash syntax, Node inline Mesh script checks. Full ZIP CRC, path safety, SHA256SUMS matching all source entries, executable installer and clean extract checks are performed separately at final packaging.

## Limits

Synthetic accounts and the existing offline regression fixtures were used; no real OTS or TAK Map production request was made. A repository-source response discrepancy remains possible on the deployed Nginx proxy at port 9444: installed forwarding/session behavior must be confirmed by post-install smoke testing. Missing optional `/usr/share/tak-server-dash/mil2525/icons.json` in the build container causes a pre-existing catalog warning, not an import failure. No production user data, token, certificate, or live service was modified.

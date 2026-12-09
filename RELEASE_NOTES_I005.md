# TAK Map v1.5.0-i005 — Stable Account Header + Server-Wide Mesh Sync

**Source baseline:** exact validated `tak-map-v1.5.0-i004.zip`, SHA-256 `bcd5174dd001176e004ed28cd6c1d392d0b3ce87f091dba3e8ca1f7c64d69ce8`.

## Changes

- Incorporates the already live-confirmed account-header no-flash patch into the complete source release. Account button is hidden until the authenticated `/api/tak-map/ots/session` returns its username, then stays stable despite older i511/i512/i534 renderers. Account dropdown features and authentication unchanged.
- Enables **any authenticated TAK Map user** (local or OTS, admin or ordinary) to manage the **one shared server-wide Mesh Sync enrollment**, without separately authenticating in the Dashboard. HTTPS is still required for private invite reads and all Mesh mutation endpoints, including i662 wrapper routes.
- Retains forced default-password change gate and JSON/same-origin safety checks; improves Mesh API errors.
- Clarifies that Pause/Leave affect the entire server; Leave requires explicit confirmation and does not delete journals. A successful Create/Mission Create still presents the invitation text even if QR retrieval fails.
- Updates i005 release version/config/header identifiers. No wire changes, data migration, per-user mesh partitioning, token logging, or changes to `token_mesh_i660.py`/transport.

## Preserved

All i004 functionality, offline maps and MBTiles, routes and NDM, VEIL, radar, Data Sync, existing mesh group secret and Mission journals, account credentials, and the `/var/lib/tak-map` persistent storage directory. No server deployment performed while assembling this package.

## Installation (Linux TAK Map host)

```bash
cd ~/Downloads
unzip -q tak-map-v1.5.0-i005.zip -d tak-map-v1.5.0-i005
cd tak-map-v1.5.0-i005
sudo ./install.sh
sudo systemctl status tak-map.service --no-pager
```

Rollback source: validated i004 full-source ZIP; install from a *fresh* extraction if rollback is necessary. For existing installed user account-header patch, i005 already contains this fix and does not need the standalone patch reapplied.

## Scope of validation

Build-time tests are offline. Live `https://HOST:9444` proxy/session behavior, real multi-user sessions and peer connectivity must be checked on the installed host. Do not infer live success from package checks.

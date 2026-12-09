# TAK Map v1.5.0-i051 — Offline map library integration

Source candidate based on verified i050 (`0c5eb0d3b0b12be93459b2436d8a33c00c85fc0fe5af0fca33cf85055f01a28b`).

- Detect USB raster MBTiles, including XTAK Offline Map Downloader `XTAK-VEIL-MAPS` v1 exports and loose MBTiles. Verify database, raster metadata, manifest checksum and tile-row convention in background.
- List verified USB maps in the Basemap stack while attached. Use existing layer controls and tile engine; remove active temporary layers and release tile connections after removal. Prefer available offline fallback if required. Do not persist temporary USB selections in user basemap preferences.
- Add Import Maps interface for server-side copy, grouped selection, capacity, transfer progress, cancellation and SHA-256 verification. Only verified completed copies enter the permanent catalog. Existing browser file upload remains available.
- Suppress identical maps using verified file content and row scheme; same-name different-content maps remain distinct. Imported files are independently stored; original USB files are not deleted by TAK Map.
- Add a root-owned read-only USB mounting helper and systemd timer, with no web-provided mount paths. Existing mounted media may be read directly when service permissions permit. Optional administrator-configured server directory imports use `TAK_MAP_IMPORT_ROOTS` (colon-separated absolute directories) in the existing server environment.
- Serialize existing permanent map catalog mutations that could otherwise race with import commits. Preserve existing maps, settings and application data.

## Boundaries

Actual physical USB hotplug, Linux filesystem driver availability, service permissions, large multi-gigabyte transfers and live Cesium imagery remain unverified. First discovery may take time while file validation runs. Verification caches are process-local; files are verified again after service restart. Only supported USB filesystems mounted under `/media`, `/run/media`, `/mnt` or the managed `/run/tak-map-usb` root are scanned. The helper does not remount already-mounted drives or execute their contents. NTFS support depends on installed filesystem drivers. Standard MBTiles with ambiguous row scheme default to TMS, with existing permanent-map scheme adjustment available after import. The server-directory interface only scans administrator-configured roots, rather than accepting arbitrary client-provided paths. Browser uploads retain the existing separate import control. Incomplete jobs do not resume after service restart; staged partial copies are discarded, while a crash between final rename and catalog registration can leave an unregistered copy for operator recovery. All same-content duplicate decisions require verification; duplicate entries can appear temporarily while verification is pending.

The RF profile library, general temporary-object persistence beyond Range Rings, and comprehensive Terrain Analysis unit audit are still outstanding. No other TAK/XTAK application is modified. See `VALIDATION_I051.md` for actual testing and limitations.

## Install

Extract the source into a fresh versioned directory and run `sudo ./install.sh`. The installer adds the read-only USB timer; it attempts to install missing util-linux/mount tools or optional NTFS fallback where supported. If rolling back to i050, stop/disable `tak-map-usb-mount.timer` and stop `tak-map-usb-mount.service` before installing the prior package; those older installers do not manage this new helper. Keep verified internal map copies and existing data.

# TAK Map

**Latest development package: v1.5.0-i053** · Web-based TAK mapping, situational awareness, terrain analysis, communications planning, and offline navigation.

> **Repository source status:** The `main` branch currently contains i004 source; the capabilities below describe the accumulated i053 development package. The source synchronization to i053 is pending. No GitHub release or tag has been created for i053.

TAK Map is a self-hosted, browser-based mapping platform that brings live TAK objects, geographic information, terrain intelligence, weather, infrastructure overlays, navigation, and decentralized data synchronization into a unified 2D/3D operational environment.

Designed for connected and disconnected environments, TAK Map supports independent operation using locally stored maps, elevation datasets, navigation graphs, and reachable Token Mesh peers. It integrates with OpenTAKServer, TAK Gateway, TAK Rig, XTAK, XTAK VEIL, and Navigation Data Manager (NDM), subject to compatible versions and configuration.

## Key capabilities

### Maps, layers, and terrain

- **2D and 3D mapping:** Interactive Leaflet 2D maps and Cesium terrain mode.
- **Layer composition:** Multiple basemaps, layer ordering, independent opacity, Blend, Tone, and map-detail controls.
- **Per-user preferences:** Server-hosted basemap selections and display preferences.
- **Offline maps:** Download, import, rename, manage, and distribute compatible raster MBTiles.
- **Custom basemaps:** Configured XYZ sources and compatible Custom XML sources.
- **Geographic download areas:** Current view, custom areas, all 50 U.S. states, and Northern, Central, and Southern California.
- **Large downloads:** Bounded batches, pause/resume, missing-tile retries, and completion of partial downloads.
- **Offline performance:** Read-only SQLite connection pooling, cached catalog lookup, native zoom handling, and optimized offline panning.
- **Map distribution:** Send prepared offline map packages to compatible EUDs.
- **Map interaction:** Cursor-centered animated zoom and configurable scroll-wheel behavior.

Downloaded imagery retains its native resolution; upscaling cannot create additional map detail. Map-provider licensing and attribution apply.

### XTAK Offline Map Downloader integration

Prepare offline map libraries on Windows with the [XTAK Offline Map Downloader](https://github.com/5lyf0x/XTAK-Map-Downloader), then deploy them to TAK Map without downloading the same imagery again.

- Supports the existing XTAK-VEIL-MAPS v1 package format and compatible loose raster MBTiles.
- Automatically discovers compatible maps on USB storage connected to the TAK Map server.
- Verified USB maps appear in **Basemap Layers → USB Maps** while connected; they disappear from the list and active layers on disconnection.
- Direct USB operation reads map files without copying them into internal storage.
- **Offline Maps → Import Maps** copies selected maps to permanent internal storage, with geographic grouping, capacity checks, progress, cancellation, staged copying and SHA-256 verification.
- Verified internal copies remain available after removing the drive; identical copies are consolidated where verified.
- Supports PNG, JPEG, WebP, TMS and XYZ tile schemes, along with administrator-configured server import directories.
- Original USB map files are protected from TAK Map deletion operations.

First-time discovery can take time while verification runs. Physical USB hotplug, filesystem compatibility, sustained large transfers and live 3D imagery require field validation. The downloader's export format is unchanged.

## Terrain Analysis

An integrated workspace for offline-capable geographic analysis using available local elevation datasets.

### Peaks

- Find distinct summits inside a selected geographic area.
- Rank peaks by elevation and configure minimum geographic separation.
- Save selected results as Local Data point markers.

### Viewshed

- Evaluate candidate observer locations, configurable observer heights and analysis ranges.
- Estimate visible terrain and visibility to selected point markers.
- Account for supported point altitude references and terrain obstructions.

### Line of Sight

- Evaluate candidate locations against multiple selected target points.
- Identify locations satisfying all required target-visibility constraints.
- Report sampled visibility and save qualifying locations.

### Elevation Profile

- Analyze elevation along compatible routes and open shapes.
- Display elevation over distance, ascent/descent, grade and numbered map vertices.
- Report available terrain sampling and coverage.

### Elevation Analysis

- Generate area-based elevation color overlays.
- Choose automatic or manual elevation scales, continuous gradients or discrete bands.
- Adjust elevation intervals and overlay opacity.
- Display a synchronized graphical elevation legend, minimum/maximum/mean elevation and elevation difference.
- Inspect sampled elevation through 2D cursor readings.
- Leave missing elevation samples transparent.

### Slope Analysis

- Generate geographic slope heatmaps within selected shapes.
- Configure thresholds in degrees or percentage grade.
- Display a graphical slope legend and sampled terrain statistics.

### RF Link Analysis

- Select point markers as radio endpoints.
- Search an offline catalog of 110 radio and antenna model identities.
- Configure frequency, channel bandwidth, transmit power, gain, receiver sensitivity, antenna height, bearing, beamwidth and planning range.
- Automatically populate available equipment specifications, with manual overrides and external antenna support.
- Display independent directional or omnidirectional antenna geometry on the map as parameters change.
- Evaluate sampled terrain obstructions, Fresnel clearance and link budget, with illustrative throughput estimates.

Terrain accuracy depends on dataset coverage, resolution and compatible altitude references. RF sectors are configured geometric coverage, not measured propagation footprints. RF range and throughput are estimates, and many catalog entries still require manual technical specifications.

## Navigation, routes, and elevation

- Manual and road-following routes, draggable waypoints, insertion on route lines, and editable saved routes.
- Local NDM / Valhalla integration for prepared regional routing graphs and offline routing.
- Preserve complete resolved route geometry; unresolved road legs remain explicit.
- Compact and extended floating route elevation profiles.
- Movable Routing Data controls and available MVUM overlays.
- Terrain-aware display of supported routes and shapes in 3D.

Road routing requires a compatible Valhalla service and a connected navigation graph for the desired route. Native NDM-to-Cesium terrain-mesh integration is not claimed complete.

## Drawing tools and geographic objects

Create, inspect, edit, store and share supported point markers, routes, polylines, circles, ellipses, squares, rectangles, polygons, freehand shapes and Range Rings.

- TAK Icon Registry with MIL-STD-2525C tactical and custom symbols.
- Point altitude, altitude reference, status and remarks.
- Move Point with draggable preview and save/cancel.
- Geometry-specific editing and measurement controls.
- Configurable stroke and fill colors, opacity, thickness and supported line styles.
- Marker-centered drawing and geodesic circle/square construction.
- Overlapping-object selection and native Local Data / Mesh editing.
- Identity-based consolidation of duplicate local and synchronized objects.

### Range Rings

- Create concentric distance rings centered on an existing point marker or a manually selected location.
- Adjust ring count, spacing, style and distance labels.
- Select and edit a ring group as one logical object.
- Automatically persist private Range Rings on the server across browser sessions and server restarts.
- Explicitly promote private rings to Local Data and publish supported objects through Token Mesh.

Older clients may only render an outer-boundary approximation. Native Range Rings compatibility in other applications requires corresponding implementations. General private persistence for other temporary objects is still under development.

## Token Mesh v6

Decentralized synchronization of supported geographic objects, position information, files and messages between compatible reachable peers without requiring a centralized TAK Server or internet connection.

### Mesh management

- Multiple simultaneous memberships, server-wide enrollment and synchronization controls.
- Invitation codes and QR enrollment.
- Independent Mesh controls, peer discovery and connection status.
- Authenticated encrypted peer communication.
- Scoped object journals, revisions, offline reconciliation and connection recovery.
- Mesh backup and recovery functions where supported.

### Geographic object and file synchronization

- Point markers, shapes, routes and supported Range Rings.
- Explicit Local Data publication, including multiple selected Meshes.
- Native editing and revision synchronization.
- Local and shared deletion controls and identity reconciliation.
- Supported file payloads up to 512 MiB, paginated inventories and chunked transfer.
- Metadata-only file inventory and on-demand retrieval where supported, with SHA-256 integrity verification.
- Objects inventory with ALL, POINTS, SHAPES and FILES categories.

### Position Location Information (PLI)

- Receive-only PLI from compatible peers.
- EUD callsign, position, status and last-known location display.
- EUD inspection and supported 2D/3D rendering.

Complete cross-platform Token Mesh v6 conformance is not claimed; interoperability depends on compatible peer versions and capabilities.

## Token Mesh Chat

Integrated floating messaging interface for compatible Token Mesh networks.

- Group and private messaging with ALL MEMBERS and individual contact selection.
- Account-specific messaging identities, signed records and encrypted private communications.
- Eight-character contact verification codes and verified/unverified contact indicators.
- Pending, Sent, Delivered, Read and Failed message states.
- Automatic read receipts for visible messages, with account preferences.
- Immediate optimistic outgoing rows, retry and reconciliation.
- Authenticated remote callsign updates, paginated conversation history and local-only Clear History.
- Notification preferences and movable, collapsible, vertically resizable chat panel.
- Thirty-day synchronization eligibility for group and private messages, subject to membership join boundaries.

Local history may outlast relay retention. Chat is independent of conventional TAK Server messaging; it does not automatically bridge networks.

## Weather and environmental awareness

### NOAA/NWS weather

- NOAA/NWS MRMS-derived radar, same-origin proxy, caching and upstream recovery.
- NWS watch, warning and advisory polygons.
- Historical radar timeline, playback and live controls.
- Independent layer visibility and opacity, with supported 2D/3D display.

### XTAK VEIL FIS-B weather

- Automatically recognizes compatible read-only weather Meshes.
- Display supported received radar, METAR, winds/temperatures aloft and other available decoded weather products.
- Independent weather layer controls without publishing back to the weather source.

Internet weather requires upstream access or available cache. FIS-B availability depends on compatible receiver coverage and decoded products. Weather is intended for situational awareness, not certified aviation navigation.

## Infrastructure and Local Data

- Organized GIS overlays and supported dataset acquisition/import.
- Per-layer visibility, colors, minimum zoom and feature counts.
- Feature search, attribute filters, inspection, coordinate copying, zoom-to-feature and export.
- Bounded viewport rendering and paging.
- Persistent points, routes, shapes and imported datasets.
- Available import provenance in object details.
- Explicit sharing to compatible TAK destinations and Token Mesh memberships.

Available infrastructure depends on installed datasets and configured sources.

## Live tracking and TAK connectivity

### OpenTAKServer

User authentication and certificate integration, live TAK objects, Missions/Data Sync, native geographic object editing and authorized Mission association.

### TAK Gateway

ADS-B aircraft and AIS maritime data, aircraft silhouettes and vessel symbols, search, object inspection and Replay with supported recorded periods, Jump and Search. Gateway Data and Replay have independent client-certificate policies.

### XTAK VEIL

Node discovery/status, optional authenticated API snapshots and WebSocket synchronization, compatible UDP CoT ingest, receiver observation provenance, APRS symbols and read-only FIS-B weather integration.

Connected services are independently configured. Availability of an integration does not imply that the external service or dataset is installed automatically.

## Personal User Settings

Account-scoped settings are retained by the server.

| Tab | Settings |
| --- | --- |
| Units | Altitude, elevation, distance, area, speed, coordinates, bearings and altitude reference preferences |
| Map | Startup map preferences, EUD icon size, point marker icon size, map label size and scroll-wheel zoom behavior |
| Drawing | Default stroke/fill colors, thickness, opacity and line style |
| Chat | Read receipts and notification preferences |
| Display | Date, time and time zone preferences |

Personal display preferences are independent of synchronized geographic objects. Unit support is implemented across supported displays and controls; the comprehensive Terrain Analysis unit audit is ongoing.

## Interface and operational awareness

- Consistent dark slate interface, themed dialogs and numeric steppers.
- Movable, collapsible terrain panels with viewport containment and searchable equipment selectors.
- Operational status indicators for EUDs, VEIL, downloads, LAN, Internet and configured TAK services.
- Administrator Split Panel: account information and actions on the left; TAK Identity and Sentinel Hub configuration on the right.
- Configure Server, User Settings and Copy TAK UID controls.
- User Settings dropdowns activate only from the actual control, not from labels or empty row space.
- Version identification in the application and login interface.

## Offline operation

| Capability | Offline availability |
| --- | --- |
| Downloaded, imported and connected USB basemaps | Yes |
| Drawing, Local Data and private Range Rings | Yes |
| Terrain Analysis / RF Link Analysis | With local elevation data and necessary parameters |
| Road navigation | With local routing service and prepared data |
| Infrastructure overlays | With locally stored datasets |
| Token Mesh and Chat | With reachable compatible peers |
| VEIL FIS-B weather | With a compatible receiver and network |
| Internet weather | Requires upstream access or available cache |

Offline operation still requires suitable local datasets, configured services and communications links where applicable.

## Recent development highlights

| Iterations | Major additions |
| --- | --- |
| **i053** | Corrected dropdown click targets across all five User Settings tabs. |
| **i052** | Administrator Split Panel, renamed configuration actions and Copy TAK UID. |
| **i051** | XTAK Offline Map Downloader compatibility, temporary USB basemaps and verified internal map imports. |
| **i050** | Elevation Analysis, graphical slope legend and terrain panel viewport fixes. |
| **i049** | Persistent private Range Rings, point icon sizing, themed numeric controls, searchable RF selectors, live antenna sectors, slope heatmaps and numbered profile vertices. |
| **i048** | Expanded Terrain Analysis workspace, RF Link Analysis and native synchronized Range Rings. |
| **i037–i047** | Terrain Overlook, Peaks, Viewshed, Line of Sight, geometry and point editing, User Settings and Icon Registry refinements. |
| **i028–i036** | Token Mesh Chat, contact verification, read receipts, reconciliation and retention improvements. |
| **i005–i027** | Multi-Mesh management, PLI, v6 transport, object/file synchronization, chat and weather Mesh development. |
| **i001–i004** | Offline map management, map renaming, tile-serving optimization and installer corrections. |

See [CHANGELOG.md](CHANGELOG.md) and [release history](docs/RELEASES.md) for retained development history.

## Installation and upgrade

TAK Map is intended for installation on a supported Linux host using the included installer. If you have the complete i053 source ZIP, extract it into a new versioned directory:

```bash
cd ~/Downloads
unzip -o tak-map-v1.5.0-i053.zip -d tak-map-v1.5.0-i053
cd tak-map-v1.5.0-i053
sudo ./install.sh
```

Do not overlay a previously extracted source directory. Routine upgrades are intended to preserve existing configuration, offline maps, Local Data, Mesh memberships and application state. Back up critical data and configuration, and retain your last working source package for rollback.

## Documentation

- [Configuration](CONFIGURATION.md)
- [Gateway Data configuration](docs/GATEWAY-DATA-CONFIG-MODAL.md)
- [Gateway certificate configuration](docs/GATEWAY-DATA-OPTIONAL-CERTIFICATE.md)
- [Replay mode](docs/REPLAY-MODE.md)
- [Release history](docs/RELEASES.md)
- [Changelog](CHANGELOG.md)

The i053 source package also contains the Token Mesh v6 specification, connection/session standard, Range Rings object specification and focused validation reports.

## Development status and limitations

TAK Map is under active development. i053 is a source candidate, not a fully certified production release.

- Many of the 110 RF equipment identities still need complete verified technical specifications.
- General private temporary-object persistence beyond Range Rings remains unfinished.
- Complete measurement-unit auditing, live 3D rendering and cross-app interoperability remain subject to further validation.
- Physical USB hotplug and sustained large-volume map transfers require field testing.
- Native NDM terrain-mesh integration is not claimed complete.
- Offline imagery and data cannot replace unavailable online services.
- RF and terrain results are planning aids, not substitutes for field measurements.
- Focused automated regression tests, including the mandatory Chromium Icon Registry suite, passed for i053; exhaustive historical regression and deployed-system validation remain outstanding.

## Version

**Latest development package: TAK Map 1.5.0 — iteration i053**

Self-hosted mapping. Offline navigation. Terrain intelligence. Decentralized communications.

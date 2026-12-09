# TAK Map v1.5.0-i052 — administrator Split Panel

Based on the exact i051 source archive (SHA-256 `da162193f859c5128efb4e59c1dd110604f89cecd104d69b06e261598b4cf1cc`). Focused source candidate.

- Implement approved Design 05 (Split Panel) from `TAK-Map-i052-Administrator-Menu-6-Designs.html`: 43/57 account rail and editing workspace, dark slate colors, typography, icons, flat section dividers, full-width rail actions and compact right-aligned Log Out.
- Keep live username, callsign, TAK UID, identity source and connection state on the left; TAK Identity and Sentinel Hub on the right. Add copy UID action (subject to browser clipboard permission). Use actual account values and option lists, not preview data.
- Rename administrator menu actions to Configure Server and User Settings. Preserve native action handlers and administrator gate. Non-administrator menu retains its previous layout and labels.
- Prevent repeated unchanged session hydration from replacing live identity inputs; allow asynchronous identity and Sentinel Hub initialization inside the split workspace. Retain stable username header.
- Limit the panel to the visible viewport, with internal scrolling on short screens. Refresh runtime manifest cache token and version markers.
- No new dependencies, migrations, API changes, server setting changes, USB map changes or cross-app changes. Existing incomplete RF catalog, general temporary-object persistence and unit audit remain backlog items.

Install from a new versioned source folder using `sudo ./install.sh`. Keep i051 unchanged for rollback. GitHub repository is unchanged.

# TAK Map v1.5.0-i053 — User Settings dropdown click targets

Focused source candidate based on hash-verified i052.

- In all five User Settings tabs, click only the native dropdown control (including its arrow) to activate it. Clicking setting names, row gaps or padding no longer activates the select.
- Replace activating HTML label associations for selects with non-interactive text referenced by aria-labelledby. Native keyboard focus, selection, accessible names, saved preferences and color controls remain intact.
- Advance release and cache identifiers to i053; retain the administrator Split Panel, existing data and dependencies.
- Add repeatable Chromium hit-target tests. No database migration, new dependencies or changes to other queued features.

Extract into a new versioned folder and run the normal installer. Keep i052 for rollback. See VALIDATION_I053.md for actual test results and limits.

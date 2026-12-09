# TAK Map 1.5.0-i023
- Fix installation of all 45 original VEIL EUD PNGs. Installer compares installed bytes and checks HTTP response bytes for all icons; Mesh 2D marker fallback added.
- Negotiate authenticated FILE_GET capability on a separate encrypted connection. Serve exact retained FILE revisions with existing v6 chunk framing, without SUMMARY, checkpoint or journal changes. No new credentials or membership migration.
- Filter outgoing foreign-origin journal summaries, operations and checkpoint watermarks when synchronizing receive-only weather membership with a VEIL weather publisher.
- Close database connections on setup failures in Mesh Chat/PLI; release database connection before streaming external payload files. Preserve existing transaction semantics.
- Extend native local editor delta to handle route link metadata, shape nodes, point coordinate attributes and preserve nested shape styles; publish validated saved shape overlays instead of stale catalog geometry.

Limitations: full installed-server EUD HTTP and all editor paths not field-tested; fallback added for Mesh 2D only. Publisher filtering tested in fixture; live VEIL interoperability not established. SQLite work is targeted, not exhaustive application-wide lifecycle auditing. No EUD identity correlation or comprehensive per-peer protection added. Ordinary v6 reconciliation still transfers FILE payloads automatically; separate FILE_GET retrieves a committed retained revision, not an independent metadata-only inventory. No change to frozen v6 core frame sequence for older peers.

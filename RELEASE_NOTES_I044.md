# TAK Map v1.5.0-i044

Based on the unchanged i043 source package.

- In the centered Local Data and Token Mesh Point Properties editor, Altitude, Unit and Status share one row, with the largest column reserved for Status. Altitude reference stays above. The five existing status options and their wire values remain unchanged. The numeric field and unit selector have minimum widths. On very narrow screens (430px or less), Status moves to the following row instead of becoming unreadable. Existing altitude conversion, empty/ground-level handling, Move Point, and Save/Cancel behavior remain unchanged.
- Preserve the available uploaded path (including browser directory-relative paths when provided) separately from the parsing filename. Preserve explicit source path metadata when supplied. Display the available Source and Import paths in automatically generated Local Data Remarks; preserve operator notes and avoid repeating matching generated provenance lines on successive saves. Paths are display metadata, not server filesystem destinations. If the original path was not supplied or recorded, fall back to the known filename. No recovery of undisclosed client absolute paths. Existing remarks length limits remain; provenance may be omitted if there is no room without truncating user notes.
- Added permanent Chromium layout/interaction and import provenance persistence checks, chained to the existing i043 regression suite. An inherited circle-cancel assertion now waits for the asynchronous native dialog close event and still requires cleanup.

No new runtime dependency, protocol change or destructive migration. Existing installation and storage paths are unchanged. See VALIDATION_I044.md.

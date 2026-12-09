# TAK Map v1.5.0-i031
- Update the recipient directory from the latest authenticated text or callsign record by sender sequence. Preserve historical message headers, trust, conversation IDs, receipts, history and membership.
- Sign and queue metadata automatically on authenticated account identity changes (existing active chat memberships), and reconcile the current name on Chat view/send; persist pending metadata independently of history. No user message required. Existing paused/inactive memberships reconcile on subsequent active chat use.
- Negotiate optional callsign records with updated peers, excluding them from legacy inventories. Preserve i030 verification/read receipts and i029 canonical framing. Standard `sudo ./install.sh` upgrade.

Baseline SHA-256: `380a834b3bbdf05d308c361032d0361ce6303fadb3a39e84097ae290250364a7`.
See docs/CHAT-CALLSIGN-EXTENSION-v1.md and validation report.

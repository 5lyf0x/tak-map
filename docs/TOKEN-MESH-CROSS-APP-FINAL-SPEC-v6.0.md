# TOKEN MESH — Cross-App Implementation Specification

**TMS-FINAL 6.0 | One TOKEN MESH = one serverless Mission + PLI + Chat**  
**Date:** 2026-12-03 (US Pacific)  
**Scope:** TAK Rig, TAK Map, XTAK Data Sync, XTAK VEIL, Mesh Chat, and future compatible clients.  
**Status:** Normative design target for future implementation; not a release or a certification of installed software.

> **Implementation directive for future chats:** This standalone document supersedes v5.0, v4.0 PLI20 and all earlier cross-app specifications for TOKEN MESH. V6 changes only SUMMARY pagination and the maximum object payload (512 MiB), including necessary negotiation, resource and compatibility rules in Sections 4.5–4.7 and 11.4. V5 retained the v3 membership/journal wire model and normative v4 Section 7.5 PLI unchanged; Section 7.6 adds normative Chat Profile 1, and Appendix C defines the XTAK host/inter-plugin contract. PLI becomes stale at 120 seconds, invalid at 300 seconds, and is removed from the normal EUD map overlay at 1200 seconds without a newly accepted valid position confirmation. From 300 to less than 1200 seconds, retain a clearly identified invalid last-known marker, never an eligible live position. After removal, last-known coordinates remain available for explicit historical reference and are not automatically erased. The user has selected a single-enrollment, one-Mesh/one-Mission model. Inspect the exact currently installed or supplied source baseline and a peer implementation before changing code. Produce a compliance/difference matrix, migration plan and validation plan. Preserve unrelated features, data and signing. Do not build, package, install or deploy an application unless explicitly requested. Never interpret the issuance of this document as proof of implementation.

## 0. Decision, rationale and source evidence

TOKEN MESH is a decentralized, offline-first alternative to a TAK Server Mission. A named TOKEN MESH is itself the shared Mission, not a network container that requires a second Mission join. More than one Mission is supported by joining more than one TOKEN MESH simultaneously. Each has an independent credential, identity, synchronized state, and lifecycle.

The previous implementation used XTM1 group enrollment followed by XMS1 Mission binding. Its failure mode was demonstrated in XTAK Data Sync D5-r8-r7 (versionCode 47), with working October 1 XTAK C1 core diagnostics:

```text
Native SEND Mesh inventory: enabled=true group=true bindings=0 disabled=0 visible=0 sendReady=0
SEND registry=0 root=0 modes=[UID_BLACKLIST] showAll=true
```

The group was enabled and joined, but no separate Mission binding existed. The SEND list had no registered recipient. This is consistent with the v2.0 contract rather than evidence of a geographic filter fault. The v3.0 model eliminates that prerequisite. Merely adding a contact row without implementing the matching journal namespace and peer negotiation would be insufficient.

### V6 change record (normative scope)

- Exact v5.0 baseline SHA-256 `bd992ff58de944cec0f0e78303c528cd64f0fa4945a1363c87a990628fc3333d`. All inherited normative requirements remain in force unless expressly amended here. Section 7.5, Section 7.6 and Appendix C remain unchanged.
- Approved: paginated SUMMARY and 512 MiB maximum individual raw object payload. Retain 96 KiB plaintext frame cap, 48 KiB raw chunks, XMS2/XTP3, XTM1, model marker, object identities, journal/checkpoint semantics and existing invitation credentials. No compression, incremental inventories, Merkle trees, new encryption, byte-offset resume or PLI/Chat changes.
- Negotiation and wire field details below are the proposed interoperable contract for v6 implementations, not proof of installed support. Older peers retain legacy mode where feasible; no forced re-enrollment. No automatic schema/identity reset.
- VEIL weather publisher-only behavior is a local application policy, not a new group-wide authorization model or an exception to durable acknowledgment rules. A participant that refuses remote state cannot claim full bidirectional convergence. Full v6 certification requires the acceptance gates in Section 11.4.

### Historical V5 change record

- Baseline: exact v4.0 PLI20 SHA-256 `3716393747d2c03bc0d5c07cbb1abfd6db17bd2a5a90aa697e085b179a65e483`. Preserve Section 7.5 verbatim.
- Add negotiated Chat Profile 1, separate signed chat records, recipient-specific DM encryption, offline relay, native integration and separate Mesh Chat plugin. The new protocol fields and host API are design decisions, not deployed behavior.
- Source baselines: D5.7 SHA-256 `68dd493bfdf0c54ca05a9e4b8bbedecddf80de3c38e839b2fc6d1515dba0ec72`; TAK Map i012 SHA-256 `c8f7079244a992c4620640e6d80de430832a24830043aa61995a02b39ef5d915`; native audit archive identified in Appendix C. Exact active code must be reaudited at implementation.
- TAK Map remains permanently receive-only for PLI; chat is bidirectional with per-account identities.

### Historical V4 change record

- User-approved scope: standardize PLI across XTAK, TAK Rig, TAK Map and future apps; preserve valid stationary positions and retain last-known positions through temporary loss and disconnection.
- Canonical inherited baseline: `TOKEN-MESH-CROSS-APP-FINAL-SPEC-v3.0.md` extracted from XTAK Data Sync D5.6; SHA-256 `097c38f141d11a1f1b71a48b2a5f300f4fe28ee85e243ef058c82d52c4575a00`.
- V4 adds normative Section 7.5, PLI conformance and lifecycle rules without changing existing v3 journal/crypto/model identifiers. The new wire profile, timing defaults, sequence persistence, retention and acceptance tests are design decisions, not proof of deployed implementation. Selected D5.6 and i009 HELLO serializers/parsers were reviewed for additive JSON compatibility; exact TAK Rig baseline and live interoperation remain to be verified.
- Clarification (2026-11-25): the user selected mandatory PLI thresholds of 120 seconds for stale, 300 seconds for invalid, and 1200 seconds for automatic map-marker removal, independent of peer connectivity. Invalid locations remain visible as clearly identified invalid last-known markers until removal, but are ineligible for live position use. Retain last-known coordinates separately for explicit historical reference after removal. These thresholds supersede earlier suggested/configurable warning, five-minute marker removal and indefinite map-display rules.
- Historical v3 terminology below refers to the unchanged object/membership model, not the current specification edition. Where inherited text differs, the explicit v4 PLI requirements govern.

### Source references and limits

- `TOKEN-MESH-CROSS-APP-FINAL-SPEC-v2.0.md`, SHA-256 `218370d551c6b5e9e247343d853e93ab21472a24792dace32729b7d4edf79543`: reviewed directly. Its separate group/Mission enrollment requirement is superseded; its security, journal, object fidelity and offline reconciliation guarantees are retained below with explicit scope changes.
- `XTAK-Data-Sync-D5-r8-r7.zip`, SHA-256 `38db8813cf9b910246c4cbaa6625f3474e4f3c87546a242a5498174fa4ac87a1`: inspected selected registration and session source. The r7 plugin enumerates separate bindings for SEND and negotiates `MISSION_OPEN` using their Mission IDs. Device log above confirms the empty binding inventory. r7 does not implement v3.0.
- v2.0 source review references: TAK Rig v0.19.4 vc281 and TAK Map v1.4.0-i659. These are historical source references, **not** instructions to downgrade or a claim about the current builds. Reinspect the actual next-build baselines of TAK Rig and TAK Map. Do not infer that their latest code matches the old review.
- Prior design: a group key authenticates group membership; legacy Mission binding is a cooperative local policy, not an independently proven cryptographic boundary. Distinct audiences benefit from distinct Mesh keys.

**MUST/MUST NOT** denote mandatory requirements for Full v6 conformance (including inherited v3 object, v4 PLI and v5 Chat semantics). **SHOULD** is a recommended default, **MAY** an optional feature. Protocol details inherited from v2.0 still require byte-level confirmation against actual source. Inherited v3.0 and new v4.0 decisions below are design requirements, not source-observed behavior. No cross-app runtime exchange, APK build, or deployment was performed for this specification.

## 1. Frozen architecture and terminology

| Concept | v2.0 | v3.0 normative target |
|---|---|---|
| Operator enrollment | XTM1 group + XMS1 Mission | One XTM1 invitation per Mesh |
| Mesh/Mission relationship | One group can contain multiple Missions | One Mesh is exactly one serverless Mission |
| Multiple Missions | Bind separately under one group | Multiple independent Mesh memberships |
| Identity | groupId distinct from missionId | `meshId = groupId = missionId` for v3 Meshes |
| Trust domain | One group key; separate local bindings | One independent 256-bit group secret per Mission |
| SEND eligibility | Requires enabled separate Mission binding | Enabled enrolled Mesh appears immediately, independent of peer reachability |
| Server requirement | None for Mesh transport | None, including create/join, local edits and catch-up |
| Storage | Per-Mission journal plus group state | Per-Mesh journal and lifecycle |
| Sync authority | Peer-to-peer, no elected master | Unchanged |
| TAK Server Missions | Separate | Separate; no automatic bridge |

```text
TOKEN MESH A (UUID A, independent key A)
    = serverless Mission A = journal A = SEND destination A
TOKEN MESH B (UUID B, independent key B)
    = serverless Mission B = journal B = SEND destination B
TAK SERVER Mission C (server identity + mission identity)
    = separate server-managed destination C
```

### 1.1 Identity rules

- `meshId` is the canonical UUID created by the creator and imported unchanged by every participant. Where existing models use `groupId` and `missionId`, both carry this UUID. A local internal binding/adapter MAY exist only as an implementation detail; it must be derived from enrollment, never require another QR or user action, and cannot select an unrelated Mission.
- Stable device UID remains independent of Mesh identity. Each origin's sequence is scoped to `(meshId, originUid)`. Reuse of the same device across multiple Meshes is normal; reuse of sequence numbers in different Meshes is permitted, within a Mesh forbidden.
- The display name is not an identifier, authorization proof or routing key. Duplicate names are allowed and disambiguated in the UI using type and a short UUID suffix. Preserve canonical invitation name; a local alias MAY be stored separately. Distributed rename is out of scope unless separately specified; never replace identity because a name changes.
- `serverIdentity` remains on existing operation serializers for compatibility; newly created v3 Mesh records use the exact canonical string `token-mesh:<meshId>` (UUID lowercase hyphenated). It is metadata, never a server connection string or routing trigger. Never infer an OTS association from this field.
- Distinct namespaces may contain objects with the same native UID; store each membership separately. No implicit union of journals or credentials, even for identical names or object bytes.

### 1.2 Non-negotiable invariants

1. Offline create/join, selection, durable local publication and later reconciliation. No peer, Internet, TAK Gateway or OTS connection prerequisite.
2. Scope all authorization, operations, peer sessions, high-water, heads, tombstones, queues, checkpoints, UI status and visibility to the Mesh UUID.
3. Preserve native geometry, CoT UIDs, origin UID, immutable operation IDs, verified content and all existing history in its original namespace. Do not rewrite legacy operations to a new Mesh ID.
4. No central master, no max-global-revision authority. Reconcile per-origin streams and individual heads, retain deletions.
5. A received Mesh update is never implicitly republished as a local edit or forwarded to a different Mesh/server. Only explicit operator publication into a selected destination creates a new operation there.
6. A Mesh secret is an invitation credential for that entire Mission, not hardware identity or user-level permission. Never share independent audiences under the same key. No logs of secrets.
7. No fake map objects, artificial coordinates, or FOV dependency for SEND recipients. Map visibility is separate from contact eligibility and network participation.
8. Pausing/leaving one membership must not alter others, or unrelated local data, Voice Mesh, TAK Server Mission state, Gateway configuration, or routing/map packs.
9. Data/journal changes must be crash-safe, upgrade-safe, and reversible via documented backup; no clear-data/rejoin requirement on normal upgrade.
10. Truthful status; a valid invite or a visible contact does not mean a peer is authenticated or a journal has converged.

## 2. User workflow and lifecycle

### 2.1 Create

1. Choose **TOKEN MESH → + → Create Mesh**; enter name (trim outer whitespace, 1–80 Unicode characters, reject controls, bounded UTF-8 encoding).
2. Generate random UUID v4 and independent 32-byte CSPRNG secret. Never derive a new Mesh key from its name, a server credential, another Mesh or a stable device ID.
3. Atomically persist membership, credential reference, canonical name, model identifier, initial enabled state and empty journal. UUID and key durable before showing success or an invite. A failed create must leave no half-joined Mesh or advertised socket identity.
4. Immediately expose a SEND destination for the new Mesh, even before any other device joins. Show join code dialog (QR and exact full manual token, Copy, Save QR PNG, Done). Do not silently export the secret.
5. No second Mission creation or XMS1 binding prompt. Start active discovery only after local commit. Existing memberships remain untouched.

### 2.2 Join

- Support manual paste/type of complete XTM1 token and QR image upload/import (PNG/JPEG/WebP, bounded dimensions/file size; camera scan where available on Android). No Internet/camera requirement. Decode locally where practical. Reject ambiguous multiple QR codes and malformed/unsupported envelopes without changing state.
- Validate canonical UUID, key length and name; distinguish v3 marker from legacy/unmarked invitation (Section 4). Present name, short ID and trust-scope confirmation before joining. Do not send the credential to third-party services.
- Joining a **different** valid Mesh adds it to the list; never replaces the current membership. Joining the same UUID/key is idempotent, preserves journal and settings and offers Resume if paused. Same UUID with different key or model must be rejected as a conflict, never silently overwritten. Duplicate name with different ID is allowed.
- After durable commit, recipient and management row appear without peer availability. Initial sync is empty/local until verified peer reconciliation; do not claim remote contents were received on import.

### 2.3 Per-Mesh lifecycle

| Local state | Discovery / sync | SEND eligibility | Local map/data |
|---|---|---|---|
| Enabled, credentials valid | Active when network available | Selectable | Retained, subject to MAP ON/OFF |
| Enabled, key unavailable/store error | No authenticated send | Visible with disabled/error reason; cannot commit publication | Retained |
| Paused | No new traffic, stop active sessions | Not selectable; may show disabled management-only status | Retained, local visibility independent |
| Left | No participation; revoke local active credential reference | Removed | Retained offline archive by default |
| Legacy migration pending | No automatic v3 transfer | Not offered as v3 SEND destination | Existing data retained, separate legacy status |

The UI may retain a global TOKEN MESH master switch as an optional convenience; it suspends the transport and SEND eligibility for all Meshes without modifying their individual enabled flags. On re-enable restore previous per-Mesh states. Do not introduce a global selected Mesh as a hidden routing default.

**Pause:** cancel/close only sessions for that Mesh, stop its discovery and publication, preserve pending operations and membership. Re-enable resumes verified catch-up. Do not generate REMOVE operations.

**Leave:** explicit confirmation naming the UUID/name and explaining that leaving removes local participation, not other members' data or invitations. Cancel scoped queued transport, remove contact and active secret from credential store, retain journal in a local read-only archive by default. Purging an archive is a separate confirmed local action; do not send peer deletion. Rejoining same UUID/key may restore archived history after verifying lineage, credentials and sequence safety. If the key was lost, require valid invitation; never resurrect a key from plaintext logs. No rejoin that resets origin counters for existing streams. An archive kept after leave must not be used for network transfers until successfully enrolled again.

**Rotation/revocation:** possession of old invite is not revoked by one client leaving. For compromised membership, explicitly create a new UUID and fresh secret, distribute only to authorized recipients, migrate approved content using Section 10. Retire old membership locally. Old peers can retain old history; do not promise remote wipe or revocation of previously received data. In-place same-ID key rotation is not specified in v3.0; reject mismatched keys rather than improvise.

### 2.4 Management UI (common semantics)

List every enrolled Mesh independently, with name, type, enabled/paused state, peer counts, live object count, pending/error indication and last successful sync. Expand per-Mesh details to show authenticated peers and bounded journal view. Offer **SYNC**, **MAP ON/OFF**, **JOIN CODE**, **PAUSE/RESUME**, **LEAVE**, local journal/history and create/join from +. Do not expose manual resolution of legitimate concurrent Mesh edits; deterministic head election governs. Retain integrity quarantine and distinct TAK Server conflict workflows. Add per-Mesh SHARE MY LOCATION and scoped PLI status/visibility per Section 7.5. Only expose optional features if implemented. Map OFF hides only that Mesh's projection, not stored operations, discovery or SEND eligibility. SYNC triggers scoped reconciliation, not clearing data, forcing remote writes or server upload.

Use compact existing visual language in each app; no redesign of unrelated controls. Icons distinguish TOKEN MESH and TAK SERVER destinations. If names repeat, display short immutable UUID and destination type. Pending/error status must not be conveyed by color alone.

### 2.5 Status meanings

- `Enrolled` = durable membership; `Discovering` = active discovery; `Peer visible` = valid authenticated HELLO observed (not a completed direct session); `Authenticated` = XTP3 proof plus protected PING/PONG complete.
- `Mission available` = both sides accepted the same canonical UUID and v3 semantics; `Syncing` = exchange in progress; `Synced with <peer>` = both phases complete with verified durable commits and valid ACK, no known gaps/failures for that exchange.
- `Offline` or `No peers` is not a failure to create or publish locally. `Paused`, `Key unavailable`, `Legacy peer / upgrade required`, `Migration required`, `Port unavailable`, `Storage full`, `Conflict` and `Sync incomplete` are distinct states.
- Never label every member synced when offline peers may be behind. Last sync is per Mesh/peer and invalidated by new local work or failed reconciliation. Pending counts distinguish unsent local operations, missing remote operations, payload verification and conflicts. Avoid pretending a journal revision is a measure of global completeness.

## 3. Native SEND and publication semantics

### 3.1 Eligibility versus write authorization

Recipient inventory MUST be derived from the active membership store, not peer discovery, server Mission lookup, server connection, XMS1 binding inventory, or Data Sync pane state. Register a stable non-geographic destination per enabled membership (with a disabled/error row if key readiness fails and the host supports disabled recipients). On selection and again before commit, revalidate membership state, credential usability, object kind, explicit scope and local policy. Do not transmit or commit a new publication to a disabled/left/corrupt Mesh.

Native contact UID in XTAK: `XTAK-MISSION:MESH:<canonical meshId>` (new v3 shape; old legacy contacts use their previous namespace). Retire only plugin-owned stale legacy recipient rows. Keep TAK SERVER IDs distinct; do not use names to merge destinations. Handle multiple checked recipients; use independent durable commits and report per-destination success/failure. No implicit server or cross-Mesh routing. Contact must not represent a real person/map marker or carry fabricated lat/lon.

### 3.2 Publication flow

```text
Object Details -> SEND -> Contacts (XTAK)
    or existing explicit Send/Share-to-Mission action (TAK Rig / TAK Map)
  -> select one or more named destinations
  -> revalidate each selected scope
  -> snapshot the authoritative native object payload
  -> durable transaction for each authorized Mesh:
       if no current live membership for object: ADD
       if live content changed: UPDATE
       if identical live content: no-op (no new operation)
       if tombstoned: require explicit restore confirmation, then fresh ADD/UPDATE
  -> acknowledge "Saved to <Mesh>" / "Queued for sync" only after commit
  -> wake only relevant Mesh scheduler(s)
```

- User may send local object(s) to multiple Meshes explicitly. Preserve native UID and original geometry; new publication is a new operation in each chosen destination with that Mesh's local sequence and new opId. Never take the source Mesh operation and change its namespace or origin. No forwarding on receipt.
- Objects explicitly published into a Mesh can subsequently be edited/removed through that Mesh's context. If an object belongs to multiple scopes, editing requires explicit affected scope(s); never silently mutate all memberships, especially from an incoming peer update. Display per-scope provenance and allow selection of variants.
- A local delete/hide is distinct from Mesh-wide REMOVE and TAK Server delete. Confirm shared deletion with Mesh name and peer impact; never cascade across scopes unless separately explicitly selected. Restore is a fresh authorized op.
- If the host native UID model allows only one visible instance, use a scoped projection registry with a deterministic local display choice and clearly indicate variants; preserve all native UIDs and scoped heads in storage. No fake duplication or rewriting authoritative CoT UID to solve display collision. An unresolved multi-scope edit must ask for scope before publishing.
- File/route/shape adapters must not offer unsupported outbound transfer; do not report success for a missing payload or unsupported kind. If a multi-destination action partially commits, list exactly which Mesh succeeded and which failed; retry failures without re-emitting already committed operations.

### 3.3 XTAK integration requirements

Register recipients on plugin startup after membership load; reconcile on create/join, pause/resume, leave, key readiness change, and native SEND-list opening. A bounded periodic repair (r7 uses approximately five seconds) MAY re-ensure contact identity, root membership and custom SEND connector. Use appropriate main/UI thread for host registry operations. Registration must not depend on TAK Server polling or the Data Sync pane opening. Verify correct custom `IpConnector` action and actual dispatch path from Object Details → SEND → Contacts. Do not remove generic host filtering or replace ordinary person contacts to make a row appear. Verify SEND with SHOW ALL both enabled and disabled; if host FOV excludes a non-geographic destination, use an explicitly scoped supported contact integration, not an arbitrary location. Keep existing core diagnostics during tests; further core edits require evidence and approval.

## 4. Invitation and wire compatibility

### 4.1 XTM1 single invitation

Keep prefix `XTM1:` and outer unpadded Base64URL encoding of compact or whitespace-varied UTF-8 JSON. Preserve existing `v:1`, `groupId`, `name` and standard Base64 `key` fields. **New v3 model discriminator**: additional JSON field `meshModel` with exact value `ONE_MESH_ONE_MISSION_V3`. This is a proposed v3 extension to the existing envelope, not an already implemented field. It distinguishes v3 invitations from v2 invites with identical base fields. New clients MUST parse it, preserve it on export and reject unsupported model values. Do not change `v` merely because the product spec is version 3.0.

```json
{
  "v": 1,
  "groupId": "<canonical UUID>",
  "name": "<Mesh name>",
  "key": "<standard Base64 of exactly 32 random bytes>",
  "meshModel": "ONE_MESH_ONE_MISSION_V3"
}
```

Validate canonical lowercase hyphenated UUID representation for newly emitted tokens; legacy inputs may normalize equivalent UUID text exactly once during approved migration after collision checks. Never normalize existing native object UIDs or origins. Bound decoded invite to 8 KiB, encoded input to 16 KiB, name to 80 characters and 320 UTF-8 bytes; reject duplicate JSON keys, unexpected types, control characters, unknown model/format versions, bad base64 and wrong key size. Transport/display whitespace around the complete token may be trimmed, not internal bytes. For images, reasonable default max 10 MiB encoded and 20 megapixels decoded, reject multiple distinct tokens. Apply equal validation in all entry paths. QR payload and copied manual token must be identical; saved QR PNG includes human-readable exact full token beneath the code (visual line wrapping only). Treat exports as bearer secrets.

Unmarked XTM1 is a **legacy invite**. Do not automatically interpret it as authorization to publish a v3 Mission, even when an installed app finds zero bindings locally (other members may have legacy data). Show a guided migration/legacy message. `XMS1` is no longer used for normal create/join/send. Retain read-only recognition for legacy migration/diagnostics; never interpret XMS1 as XTM1 or automatically grant membership from it. `XMT1` is server Mission authorization and stays separate. Voice Mesh, certificate-based TAK Mesh and PTT invitations stay separate.

### 4.2 Compatibility strategy and v3 peer model agreement

Preserve existing XMS2 discovery framing, XTP3 handshake and record cryptography, XMD3/operation serializers and phase ordering exactly. Reuse `MISSION_OPEN`, `MISSION_ACCEPT`, `MISSION_REJECT` rather than inventing a new transport; in v3 the only permissible Mission UUID inside an authenticated Mesh session is its own group UUID. Product spec version 3.0 is not a new wire magic or AES/HKDF version.

To avoid falsely treating an old client as v3, add the same `meshModel` string to the existing authenticated `MISSION_OPEN` and `MISSION_ACCEPT` JSON messages. Verify this additive field against all current serializers/parsers; implement in every v3 client before releasing. `MISSION_OPEN` sends canonical `missionId` and `meshModel`; the server checks both against the authenticated session and its enabled membership, echoes exact `missionId` and `meshModel` in `MISSION_ACCEPT`. Reject mismatch or absent marker using existing `MISSION_REJECT` with `reason` = `unavailable` (detailed local status). If ACCEPT lacks/mismatches marker, close that reconciliation before SUMMARY or data. Do not add unsolicited frames or assume a legacy parser ignores unknown fields. An optional HELLO model hint MAY aid UI but is not the authenticated decision. No fallback to arbitrary XMS1 IDs in a v3 session.

| Pair | Behavior |
|---|---|
| v3 ↔ v3, same Mesh ID and key, enabled | Authenticate, negotiate canonical UUID and model, reconcile |
| v3 ↔ v3, different UUID or key | Reject before data |
| v3 ↔ legacy, valid old group credential | May discover/authenticate if old wire parser allows; no v3 journal transfer; report upgrade/migration required |
| Legacy invitation opened on v3 | Identify as legacy; explicit migration flow, no silent reinterpretation |
| v3 invitation opened on legacy | May reject or import only group (verify on devices); never claim working v3 Mission sync |

Full v3 interoperability requires coordinated updates across TAK Map, TAK Rig and XTAK Data Sync. Preserve old wire framing for safe rejection, not a claim of old/new application-level convergence. No legacy peer may advance a v3 journal checkpoint unless a future explicitly approved compatibility profile establishes all required guarantees. Do not add a hidden compatibility bridge. Optional legacy functionality, if retained during transition, must use separately labeled stores and sessions, never mix with v3 state.

### 4.3 Existing discovery contract (retained from v2.0; verify byte-level source)

- UDP discovery port: **42420**; encrypted directed IPv4 broadcast on usable interfaces; latest TAK Rig also has bounded source-addressed unicast probing for LAN/VPN/overlay networks and direct refresh to known peers.
- Standard `XMS2` datagram framing: **4-byte ASCII `XMS2`**, one-byte version **2**, **16-byte group UUID** in canonical binary UUID order, **12-byte random AES-GCM IV**, ciphertext including **16-byte tag**. The initial 21-byte magic/version/UUID header is AES-GCM **AAD**.
- An encrypted JSON `TOKEN_HELLO` uses `type`, protocol `v:3`, `groupId`, `origin` (device UID), `callsign`, `team`, `directPeerPort` (the **actual** listener port), `instanceId`, `sentAt`. V4 adds the normative optional-on-wire `pli` object (Section 7.5); a missing field is valid legacy discovery, not a location or withdrawal. Bounds: **1200-byte safe datagram** and a capped decoded JSON payload.
- Ignore unknown groups, invalid versions, failed authentication, a peer's own UID/instance, malformed/oversized packets and stale/mismatched identity. **Seeing HELLO alone does not authenticate a direct peer session.**
- Mesh traffic is network-agnostic: **LAN, ethernet, Wi-Fi and reachable VPN/ZeroTier overlays** can participate where their OS routing/firewall permits. Avoid interface-name hardcoding (`tun0`, `zt*`) or assuming a VPN supports broadcast.
- Bounded unicast probing is allowed, **not** unrestricted subnet scanning. Prefer existing peer-address refresh and user-configured Advanced peer targets where needed.
- Approximate periodic discovery/reconciliation cadence in newer TAK Rig: **7 seconds** with immediate wake-up for local edits/events. This is an observed default, not a protocol security primitive.

**Multi-Mesh requirement:** use one process-level UDP listener on the discovery port where supported, parse only the fixed header for a candidate UUID lookup, select that Mesh's key, verify GCM authentication, then dispatch to a peer table keyed `(meshId, peerUid)`. Unknown/disabled UUIDs are ignored before decryption. Outbound HELLO is separately encrypted for each enabled Mesh; rate-limit total fanout across memberships. Never send all group keys or an unencrypted membership list to peers. A shared listener does not merge trust domains. A platform-specific alternative socket strategy is permitted only if it works reliably with simultaneous memberships without port collision.

### 4.4 Existing authenticated direct connection (retained; verify source)


- Advertise/listen on TCP **42421** by preference, with source-verified fallback through **42421–42452** (32 attempts). Connect to the peer's **advertised** actual port; do not assume 42421 is always free.
- Framing magic `XTP3`, version **3**; direct client/server exchange contains UTF-8 length-prefixed group ID and UIDs, independent **32-byte nonces**, and HMAC-SHA256 challenge/proof based on the group key and a role-specific transcript.
- Verify intended server UID, group UUID, nonce/proof, and the claimed peer UID before treating the session as authenticated. Current group-key proof identifies a *member holding the shared secret*, not hardware-attested identity: a stolen group token can impersonate a UID.
- Derive direction-specific AES-256-GCM keys through **HKDF-SHA256** with nonce-based salt and role/group/UID information; frame records with 4-byte big-endian length and authenticated GCM ciphertext. Per-direction counters start fresh for every session, with a **4-byte nonce prefix + 8-byte counter** to create a 12-byte nonce; include the role/direction/counter session string as AAD. Reject replay, truncation and counter reuse. The exact source uses `XTAK-MESH-V2|...` HKDF info and `XTAK3|...` AAD; follow source precisely.
- `TOKEN_PING`/`TOKEN_PONG` over the secure channel are required to transition to `Authenticated`.
- Bound frames to approximately **96 KiB plaintext** (with GCM overhead on ciphertext), read timeouts, session limits and retry backoff. Avoid sending unsupported optional direct-share frames to the older plugin.
- Peer UID ordering, session leases, busy responses and capped retries prevent competing connections spinning indefinitely; preserve current peer pairing semantics.

**Multi-Mesh requirement:** one process-level TCP listener may serve multiple memberships. Parse the bounded handshake group UUID, resolve its enabled credential, authenticate with only that credential, bind the resulting channel immutably to that Mesh and peer UID. No switch to another Mesh on an existing secure channel. Any disable/leave during negotiation or transfer invalidates the membership generation and cancels its sessions. Serialize writes on a channel; allocate independent session nonces/counters. Peers common to two Meshes use separate authenticated channels. Do not rely on peer IP address, name, callsign or a global current group to choose authorization.

### 4.5 Mission negotiation and exchange order

After successful XTP3 proof and secure PING/PONG, accept only `MISSION_OPEN` with `missionId == authenticated meshId`, matching v3 model, active enabled membership and available storage/lease. Validate the same condition for every incoming record and operation; reject mismatched Mission UUIDs, out-of-scope heads, or records associated with another channel. Hold one active reconciliation lease per `(meshId, peerUid)`; release on completion, timeout or cancellation. For busy lease, use existing `MISSION_REJECT` reason `busy` and bounded retry. No second credential, no secondary user Mission selection.


Client: `MISSION_OPEN` → accept → send complete `SUMMARY` exchange → receive complete `SUMMARY` exchange → send missing `OP_*` and `CHECKPOINT` → `CLIENT_DONE` → receive remote `OP_*` and `CHECKPOINT` until `SERVER_DONE` → `CLIENT_ACK_DONE`.

Server: receive open → reply accept/reject → receive complete client `SUMMARY` exchange → send complete server `SUMMARY` exchange → receive client data until `CLIENT_DONE` → send server data and `CHECKPOINT` → `SERVER_DONE` → receive `CLIENT_ACK_DONE`.

Normal successful completed session is distinct from discovery, auth-only ping, or an accepted Mission that has not finished state reconciliation.

### 4.6 Payload transfer and bounds (v6)


- **`SUMMARY`**: per-origin `highWater` map + array of serialized object `heads`; one legacy frame or negotiated pages per Section 4.6.1.
- **`OP_META`**: contains serialized immutable operation metadata.
- **`OP_CHUNK`**: base64-encoded binary chunk, sequential `index`.
- **`OP_END`**: `id`, expected SHA-256 `hash`, and `size`.
- **`CHECKPOINT`**: advertised `highWater` for verified history-prefix adoption.
- **`CLIENT_DONE` / `SERVER_DONE` / `CLIENT_ACK_DONE`**: end-of-phase and completion control records.
- Transfer payloads in **48 KiB chunks**, with **512 MiB (536,870,912 bytes) maximum per raw payload when negotiated; otherwise 32 MiB (33,554,432 bytes)** and **96 KiB frame cap**. Stream to bounded temporary storage. Before durable commit, check mission authorization, op identity, payload length, chunk ordering, hash and storage limits; reject or quarantine corrupted/oversized/malformed payloads. Do not surface unverified files or parsed XML on map.
- Store payloads by **SHA-256 content hash**; transfer verified checkpoint/retained current heads when full old op history is compacted.
- Normative v4 PLI is carried only in encrypted HELLO (Section 7.5). Normative v5 chat uses separately negotiated Section 7.6; pre-v5 chat extensions are not interchangeable. Optional TAK Rig extensions: direct share `SHARE_META`, `SHARE_CHUNK`, `SHARE_END`. **Older XTAK Data Sync implementations may not fully support these; guard new frames by proven peer capability.**

#### 4.6.1 V6 authenticated capability negotiation and SUMMARY pagination [NORMATIVE]

**Discovery hint:** an enabled engine supporting either extension MAY include `"objectSync":{"summaryPaging":1,"maxPayloadBytes":536870912}` in authenticated encrypted TOKEN_HELLO. Omit unsupported fields; omit the hint if needed to preserve the inherited 1200-byte datagram bound and normative PLI. The existing Chat hint remains independent. Hint alone never authorizes extensions. Implementations supporting v6 MUST advertise their implemented extensions when the datagram budget permits. No product-version inference.

**Negotiation:** only after XTP3 authentication and secure PING/PONG, the initiating peer offers an `objectSync` object in `MISSION_OPEN` when its local capability and peer's matching-scope HELLO hint both support the extension. Server echoes the accepted subset in `MISSION_ACCEPT`, constrained by local support and offered values. Only exact integer `summaryPaging:1` and integer `maxPayloadBytes:536870912` activate the respective extension; the only legacy limit is 33554432. Missing/unsupported fields mean legacy for that feature. Reject malformed, unoffered or mismatched accepted extensions before data, with scoped error; never guess support. Verify additive parser compatibility on exact legacy baselines before rollout. Unknown fields are not a license to send unnegotiated frames. Session-local negotiation is immutable and independent of Chat negotiation. No key or Mesh ID changes. Example offer and accept (same `objectSync` subset, existing fields preserved):

```json
{"type":"MISSION_OPEN","missionId":"11111111-2222-4333-8444-555555555555","meshModel":"ONE_MESH_ONE_MISSION_V3","objectSync":{"summaryPaging":1,"maxPayloadBytes":536870912}}
```

When paging is negotiated, every SUMMARY frame (including empty or single-page snapshots) MUST have the existing fields `type:"SUMMARY"`, `highWater` object and `heads` array plus `snapshotId` (canonical lowercase UUID string), `pageIndex` (zero-based nonnegative integer), `final` (boolean), `headCount` and `originCount` (nonnegative integer totals for the entire snapshot, repeated identically on every page). Legacy mode sends exactly one original SUMMARY with no pagination fields. Pages use the existing JSON and AES-GCM framing, with no additional page ACK or new message type. Example empty snapshot:

```json
{"type":"SUMMARY","snapshotId":"22222222-2222-4222-8222-222222222222","pageIndex":0,"final":true,"headCount":0,"originCount":0,"highWater":{},"heads":[]}
```

- Construct one consistent logical snapshot of contiguous `highWater` and current winning heads, including tombstones, before sending. Use a transactional read snapshot or bounded immutable spool; do not hold a writer lock while sending network data. Preserve the necessary operations/payloads against compaction until the session releases its snapshot. Concurrent later writes remain eligible for subsequent reconciliation. Never advertise a checkpoint newer than the snapshot.
- Emit complete highWater entries and complete head records without splitting a record; each entry appears exactly once across pages. Empty maps/arrays are allowed; a nonfinal page MUST contain at least one entry. Ordering within each collection is not semantically significant; recommended deterministic ordering is UTF-16 origin, then kind/native UID for heads. Page indexes MUST be contiguous. Declared totals MUST be consistent on every page; accumulated unique counts MUST NOT exceed them, and `final:true` is valid exactly when both totals are met. Do not allocate arrays based on untrusted declared totals. Target serialized UTF-8 plaintext at most 81920 bytes including envelope, not a fixed object count. A single otherwise-valid entry larger than target may occupy a page alone up to the hard 98304-byte plaintext cap; larger entries fail explicitly, never truncate. Bound encrypted length using existing GCM framing. Snapshot ID and page index overhead count toward limit.
- Receive strictly contiguous pages from index 0 through exactly one `final:true`; all use same snapshot ID, Mesh/session/direction and active membership generation. Reject malformed/duplicate JSON keys, noninteger or negative page indices, inconsistent IDs or totals, premature/incorrect final flags, repeated highWater keys or `(kind,uid)` heads, invalid identities/scopes/sequence ranges, duplicate or conflicting op identities, unexpected frame types, empty nonfinal pages and premature disconnect. A frame after final is interpreted only in the next existing phase, never appended to the completed snapshot. Use inherited head validation; verify content when operations are received. Do not apply any inventory as journal state or advance a checkpoint from it alone.
- Stage pages in bounded memory or indexed temporary storage, enforcing explicit byte/entry/page/time/disk quotas and idle deadlines; do not allocate based on remote counts. A quota failure aborts the affected session with actionable local status; do not truncate or silently omit heads. The former single-frame object-count restriction is not a protocol object-count limit. A local quota is allowed, but must be visible and measured. Dispose of incomplete staging on disconnect, pause, leave, generation change or timeout. Retry with a new snapshot, not a partially accepted inventory. No independent cryptographic proof of completeness against dishonest group-key holders is introduced.
- Preserve role sequence in 4.5: client sends all pages, server validates complete client inventory, server sends all pages, client validates complete server inventory, then existing OP/CHECKPOINT/DONE phases proceed. No reconciliation, checkpoint adoption, phase completion acknowledgment or success from a partial inventory. The complete reconstructed logical SUMMARY has exactly the existing meaning. Legacy peers must receive only legacy SUMMARY. If it exceeds frame or legacy peer resource limits, stop with compatibility/capacity status; no truncated inventory or false success.
- CHECKPOINT remains its existing single-frame format; a very large **origin map** can still exceed that frame. Preflight the exact checkpoint encoding before transferring data, fail explicitly if it cannot fit; no checkpoint splitting or omission in v6. This is separate from the removed head-inventory restriction.

#### 4.6.2 V6 larger payloads [NORMATIVE]

- Maximum raw bytes per payload inclusive: 536870912 when mutually negotiated, otherwise 33554432. Apply to existing POINT/AREA/ROUTE/FILE transfer envelope; local content validation and file publication capabilities remain independent. Chat limits and optional direct-share protocols are unchanged. Never put a large payload inline in an encrypted JSON frame, a UI IPC message or a single RAM buffer. Existing OP_META metadata and OP_END format remain unchanged.
- Send sequential zero-based OP_CHUNK records of up to 49152 raw bytes, base64 encoded (65536 characters for a full chunk). Full-size transfer requires 10923 chunks with a 32768-byte final chunk. Nonempty chunks only; zero-byte payload has no chunks. Validate indices, cumulative length, advertised size, hash, frame caps and existing identity/scope checks; use wide integer arithmetic. Sender SHOULD fill chunks except last. Reject unsupported or oversized payloads before sending/accepting bytes; do not reinterpret the limit as aggregate Mesh size.
- Stream from immutable content or stable file descriptor, and into private bounded temporary storage; incrementally compute SHA-256 and check expected size. Reserve storage including temporary and durable copies, account for simultaneous transfers and quotas. Commit only verified content and immutable operation atomically (or crash-safe staged commit); no projection/ACK before durable verification. Preserve existing file path sanitization and content parsing bounds. A 512 MiB wire allowance is not permission for unbounded XML, geometry, memory or native UI parsing. Audit BLOB materialization, IPC, serializers, preflight and hashing paths per application.
- Keep progress-aware read/write idle timeout, bounded overall session budget sized for supported slow links, membership-generation cancellation, bounded worker concurrency and retry backoff. Long active transfer must not fail solely due to a legacy short fixed deadline; neither stalled nor abusive transfers may occupy workers indefinitely. Release resources and partial staging on failure; retain already verified durable operations. Retry whole incomplete payload with existing op ID; byte-offset resume is not added. No false completion when a required payload cannot be transferred to a legacy or quota-limited peer. Show actionable compatibility/storage error; never skip required heads to adopt a checkpoint. Existing safe journal reconciliation remains authoritative.

### 4.7 Scheduler and network lifecycle

Use event-triggered wake-up and approximately seven-second reconciliation cadence while active, with jitter and backoff. Bound concurrency across all enrolled Meshes, peer table sizes, unauthenticated connection counts, packet handling, payload quota, retry rate and task queues. Start with a configurable small worker pool (e.g. 2–4 concurrent authenticated reconciliation tasks per device; one active lease per Mesh/peer), fair round-robin across eligible Meshes; rate-limit unauthorized connection attempts. Do not spawn an unbounded thread or scanning loop per membership. No broadcast/unicast activity for paused, left or migration-pending groups. Close common listeners only when no active membership needs them. Preserve optional bounded known-peer and explicit Advanced peer targets scoped to Mesh; use OS routing for LAN/Wi-Fi/VPN/ZeroTier, no unrestricted subnet or Internet scanning. Handle network interface churn, Android sleep/wake and service restarts without losing journals. Record per-Mesh backoff and last success, not a global sync flag.

## 5. Durable model, journal and projections

### 5.1 Canonical records and storage

Suggested logical model (implementation storage format may differ, invariants are mandatory):

| Record/key | Required fields and meaning |
|---|---|
| Device | Stable local origin UID; app instance/session ID distinct from UID |
| Membership `(meshId)` | Canonical UUID, canonical name, optional local alias, model, enabled flag, lifecycle/generation, credential reference, local map visibility, creation/join time |
| Credential `(meshId)` | Protected 32-byte key, never browser-readable metadata or ordinary DB dump |
| Origin `(meshId, originUid)` | Next local sequence for own stream, contiguous high-water, safely adopted checkpoint, retained gap/identity information |
| Clock `(meshId)` | Persisted Lamport max |
| Operation `(meshId, opId)` | Immutable metadata and content-hash reference; unique `(meshId, originUid, seq)` |
| Head `(meshId, kind, nativeUid)` | Winning immutable op, tombstone flag, verified payload |
| Payload | SHA-256 verified bytes, bounded storage, reference accounting; access only through authorized Mesh records |
| Peer `(meshId, peerUid)` | Last HELLO, actual port/address, session state, last success, bounded retry and known-peer data |
| Outbox/wake state `(meshId)` | Durable pending reconciliation intent; no OTS replay side effects |
| Projection `(meshId, kind, nativeUid)` | Scoped local render linkage, visible/suppressed state, origin provenance |
| Legacy archive | Original identifiers, immutable journals/heads/tombstones and migration report; not active v3 data |

Use one durable transactional store (e.g. SQLite, or atomic journal records with recovery) or independent stores per Mesh with identical invariants. Namespace all caches, mutexes, singleton helpers, selected destinations and storage paths. Do not key session/peer/operation state by UID alone if it can cross Meshes. Shared content-addressed blob storage is allowed only with transactional refcounts and access control; deleting one Mesh must not remove a payload referenced by another. Do not expose cross-Mesh blob existence or bytes via a naked hash lookup. If old code stores one active group and list of bindings, replace with a membership collection plus a derived per-Mesh adapter to existing journal engine. No process-global mutable key or current group switching during parallel sessions.

Existing operation JSON field names and types stay unchanged. New operations use `missionId=meshId`, `missionName` canonical name, and `serverIdentity=token-mesh:<meshId>` (Section 1). Keep original metadata for archived legacy operations. Sample placeholder values (not a real operation):

```json
{
  "missionId": "<mesh UUID>",
  "missionName": "<canonical Mesh name>",
  "serverIdentity": "token-mesh:<mesh UUID>",
  "origin": "<stable originating device UID>",
  "seq": 377,
  "rev": 381,
  "opId": "<unique operation UUID>",
  "type": "UPDATE",
  "kind": "ROUTE",
  "uid": "<native object CoT UID>",
  "baseFp": "<prior object fingerprint or empty>",
  "resultFp": "<new object fingerprint>",
  "payloadHash": "<SHA-256 hex>",
  "payload": "",
  "payloadSize": 12345,
  "created": 0,
  "baseline": false,
  "repair": false
}
```

Operation types `ADD`, `UPDATE`, `REMOVE`; kinds `POINT`, `ROUTE`, `AREA`, `FILE` (capability-gated). Inline `payload` vs streamed bytes follows existing serializers. Verify hash, type, size, scope and identity before commit. Preserve exact fingerprints and native payload bytes; do not compute from simplified render geometry.

Atomic local mutation: validate current membership generation, allocate sequence and Lamport revision, create op ID, write verified payload, immutable operation, current head and outgoing-work marker as one transaction or recoverable commit. Signal UI/scheduler only after durable success. Incoming verified records update Lamport and head idempotently without being re-emitted as local edits. Persist tombstones and collision evidence. Store per-scope provenance in projection, not by altering source CoT.

### 5.2 Journal progress: per origin, not single global integer

**Final invariant**: `highWater[(mission,origin)]` is the greatest `n` for which **every** sequence `1..n` has either (a) been durably verified as an operation or (b) been covered by a securely adopted, complete checkpoint. A maximum observed value is forbidden. Maintain out-of-order sequences above the cursor as a set and recompute the contiguous prefix. `SUMMARY.highWater` MUST NOT skip a gap. Do not substitute wall-clock timestamps or a maximum Lamport revision for completeness.

If sequence allocation is stored before the operation and a crash interrupts creation (a behavior to inspect in existing implementations), do **not** reuse the reserved sequence or advance high-water past the hole. Remediate through a locally verifiable no-op/compaction recovery mechanism **without sending an unrecognized operation type to legacy peers**, or choose transactional sequence allocation as the standard for new writes. Never fabricate a missing user edit; mark unrecoverable history as needing checkpoint/state repair.


**[REQUIRED] The primary progress indicator is a mapping from originating UID to its highest contiguous sequence for each Mission.** Do not compare global counts, timestamps, `rev`, or `max(seq)` to decide which peer has all data.

Example for one Mission:

| Origin stream | Device A — TAK Map | Device B — XTAK |
| --- | ---: | ---: |
| A's operation sequence | 381 | 376 |
| B's operation sequence | 42 | 45 |

Results: **B needs A:377–381** and **A needs B:43–45**. After verified transfer both have at least `{A:381, B:45}`; neither was globally “the newer device.” Current object heads must also be compared to recover state after historical compaction.

**Contiguous matters:** if a receiver has `{seq: 1, 2, 4}` but lacks 3, it must advertise `highWater=2`, *not 4*. Otherwise the sender may believe 3 was already received. If a verified checkpoint covers 1–3, the contiguous high-water may be 4. Keep explicit gaps or request/reconcile with current heads; do not simply compute `MAX(seq)`.

**Historical source finding:** v2.0 reported a max-observed cursor in older XTAK and a contiguous cursor in older TAK Rig. Verify actual target source. Every v3 client MUST use contiguous/checkpoint behavior, retain valid history and not trust historical max-water values as proof of completeness. Run a one-time validation/repair pass on retained history; do not advance old cursor blindly.

### 5.3 Lamport clock and **final** object-head resolution [NORMATIVE]

- Local mutation: allocate `rev = max(persisted mission Lamport, observed remote Lamport) + 1` together with an origin sequence and op ID. Receiving a valid op updates the local Lamport maximum even when its object head loses.
- Define `ordinaryBaseline = baseline == true && repair == false`. A non-ordinary baseline (normal edit or deliberate `repair=true`) outranks any ordinary baseline regardless of revision. An ordinary baseline **never** supersedes a normal user edit merely because it has a large `rev`.
- Otherwise compare signed 64-bit `rev` (greater wins); if equal compare `origin` using **Java/Kotlin `String.compareTo` order (case-sensitive UTF-16 code units, no locale)** (greater wins); if still equal compare `opId` the same way (greater wins). A Python or other-language client MUST reproduce this exact ordering (not locale collation or UTF-8 byte ordering) so it agrees with existing Android clients even for non-ASCII UIDs. Preserve existing exact UID strings; do not case-fold or normalize them differently on each device. Do not rename UIDs or rewrite revisions.
- The **tertiary opId tie-break** is mandatory across all v3 clients. The v2.0 review identified a discrepancy in older Android baselines; verify actual target code. Same wire fields do not guarantee identical semantics.
- If two different payloads claim the **same `opId`**, or two different op IDs claim the **same `(missionId, originUid, sequence)`**, treat this as an identity/fork/integrity conflict. **Do not silently pick a payload, overwrite one under the same ID, or advance the high-water**. Quarantine the collision, preserve evidence without exposing secrets, and request explicit operator repair. This is a shared-group trust limitation; an XTM1 bearer is not a unique hardware identity.
- Winner selection is per **`(missionId, kind, nativeObjectUid)`**. A larger `rev` on a different object or different device does not replace the entire Mission or peer state. Non-winning operations may still be needed for history, repair and compaction safety.
- On a legitimate same-object concurrent edit with no identity collision, convergence chooses one deterministic current head. Preserve enough information to offer a non-destructive **conflict review / restore as a fresh operation**; never blend XML fields or line geometry heuristically.

### 5.4 Tombstones and delete scope

- `REMOVE` operation becomes a current **tombstone** if it wins the deterministic head election; sync it like any other operation.
- Retain tombstone heads across checkpoint compaction, reconnects and application restart. Missing tombstone = risk of old peer resurrecting removed object.
- **Delete local** is not necessarily the same as **Delete on server** or **DELETE for Mesh peers**. Keep local-hide/suppression state separate from an authoritative synchronized REMOVE. Show explicit scope and confirmation where deletion could affect peer/server data.
- An intentionally restored object must be a new authorized operation with a higher applicable head, not an accidental replay of obsolete content.

### 5.5 Baseline seeds and repair

- `baseline=true, repair=false` seeds advertise an already-existing Mission object (for example server-authoritative initial state) for late joiner catch-up **without** fabricating an operator mutation or scheduling an OTS replay.
- `repair=true` is an explicit current-state reconciliation action, not an unprompted server mutation. Preserve both flags end to end.
- TAK Server reconnection is independent of v3 Mesh state. Never blindly upload seeded server snapshots, received Mesh objects or repairs as server edits. Any explicit cross-destination publication is a new scoped operator action; automatic bridging is outside this specification.

### 5.6 Compaction and checkpoints — final safe adoption [NORMATIVE]

Compaction MUST retain (a) each current object head including tombstones, (b) the verified payload for every live head, (c) per-origin contiguous checkpoint/history boundary, and (d) enough duplicate/collision information to reject old records after compaction. Prune only a **verified contiguous prefix** of operations; retaining a later operation does **not** make a gap earlier in the stream disappear. A time/size limit (such as the observed ~5,000 ops/Mission) is a **soft trigger for safe compaction**, not permission to discard randomly selected operations.

**Receiving a `CHECKPOINT` in the retained frame format**: authentication of the TCP channel by itself is not evidence of a complete replicated Mission. A receiver MUST (1) retain the complete validated sender `SUMMARY` (all negotiated pages) as the transaction's proposed state, (2) receive and hash-verify every needed current head payload and tombstone, (3) check that the local head for each advertised object is **identical to or deterministically newer than** the sender's head and that its payload is durably committed, (4) ensure the announced checkpoint does not exceed that sender's advertised per-origin `SUMMARY.highWater`, (5) atomically persist adopted checkpoint **with** the verified state, and (6) acknowledge only a completed phase. If any payload, head or identity check fails, do not adopt that checkpoint; retry later. No component may advance just because a CHECKPOINT frame arrived.

When the remote has already compacted an old sequence, a late peer is rebuilt from **current heads + retained tombstones + bounded checkpoint**, then subsequent retained operations, without manufacturing fresh ADDs. A received operation with `seq <= checkpoint` is ignored as old only **after** that checkpoint has been safely adopted. An app without an active matching v3 Mesh membership and negotiated model must not accept the snapshot at all.

**Trust limitation:** The current group-key-authenticated wire format supplies no independent cryptographic completeness proof (such as a signed Merkle root) for a dishonest insider's `SUMMARY`. These rules protect against ordinary truncation, crashes, missing payloads and buggy peers, but **do not establish a Byzantine-trust security model**. Do not describe this mechanism as independently certifying hostile peers.

### 5.7 Scope, storage exhaustion and recovery

Reject incoming op if authenticated channel Mesh UUID, negotiated Mission UUID, operation `missionId`, or associated SUMMARY/head scope differ. Do not accept metadata in place of a verified payload. Scope sequence uniqueness and head resolution to each Mesh. Preserve received opId, origin, rev and payload. If storage limits are reached, stop the affected reconciliation, leave acknowledged state unchanged, show actionable error and retry after recovery; do not randomly delete journal heads or tombstones to make space. A storage repair on Mesh A cannot advance Mesh B's cursor. On restart, validate credential references and journal integrity; reconstruct from durable verified records, not transient UI counts. Acknowledgments only after durable commits; handle interrupted writes/temp files, cancellation and duplicate retries.

## 6. Reconciliation algorithm

```text
LOAD all durable memberships, journals and stable device UID
FOR each enabled, valid v3 membership M (fair bounded scheduler):
    advertise/discover M under M.key; track peers by (M.id, peerUID)
    authenticate direct session under M.key; bind channel to M.id
    secure PING/PONG; negotiate MISSION_OPEN(M.id, v3 model)
    if rejected/mismatched: record scoped reason; no SUMMARY or data
    snapshot local SUMMARY {contiguous highWater by origin, current heads}
    exchange complete SUMMARY (legacy or negotiated pages) following the existing role-specific frame order
    reconcile retained operations missing by origin and missing/older heads
    verify every OP_META/CHUNK/END against scope, identity, bytes, hash and negotiated limits
    commit idempotently; resolve deterministic head; keep tombstones
    adopt only safe verified CHECKPOINT boundaries with durable state
    complete role-specific DONE/ACK phases
    update per-(M,peer) status; project verified winning heads without echo
ON local authorized publication or edit:
    commit scoped journal transaction; wake M scheduler immediately
ON pause/leave/network failure:
    cancel only relevant session(s); retain committed state and pending work
ON reconnect/restart:
    resume from durable per-Mesh/origin cursors; never replay as new ADDs
```

Exact frame order is in Section 4.5. Peer discovery/authentication is not a synchronization result. No global newest device, no max(rev) shortcut, no implicit merge across Meshes. Selective retries must not let one bad membership starve another. If a session is cancelled by a membership generation change, prevent late callbacks from marking the removed/paused Mesh synced or restoring its contact. Local committed writes remain durable even if no peer is reachable.

## 7. Native object fidelity

### 7.1 Point

Preserve native CoT XML/UID/type, original affiliation, `__milicon`/`__milsym` SIDC, icon/usericon metadata, coordinate and altitude, time, callsign, and other required Mission fields. Do not substitute a generic render-fallback SIDC as the authoritative object type. Location edits use native CoT where possible. Separate local visibility/suppression from shared deletion.

### 7.2 Route

Preserve route UID, all actual curve/road geometry vertices, waypoints/control points separately when available, total length and per-leg distances as derived metadata, and original route CoT/metadata. TAK Map's successful i658/i659 snapped-route saving is the correctness baseline: round-trip through Mesh **must not** convert a 253-vertex snapped route back into a two-point straight line. A receiving app that cannot edit the route must still faithfully render/store the original full geometry and avoid lossy re-export.

### 7.3 AREA/Shape

Preserve native polygon/rectangle/circle/ellipse semantics, geometry, styling stroke/fill and alpha, rotation, original UID and associated Mesh. A rendered shape might be simplified for the map, but the native payload and identity must remain intact for peer re-sharing. Keep consistent scope for Move/Delete/Restore operations.

### 7.4 FILE

Support received verified FILE payloads only within existing bounded transfer rules. Don't advertise outbound publishing unless implemented and tested in the target app: older plugin documentation explicitly distinguishes remote FILE reception from local FILE publication. Never execute files or trust filenames/paths from peers; sanitize and store in dedicated non-executable storage.

### 7.5 Normative PLI (Position Location Information) — v4 profile

PLI is live peer presence, **not** a Mission object. Every Full v4 application MUST receive, validate, display and manage PLI; an application with an actual EUD location source MUST also support transmission subject to explicit consent. A headless server without an authoritative self-location MUST receive PLI without fabricating a position. Chat and direct share remain optional, separately gated features. PLI has no dependency on OTS, Gateway, a browser login, journal convergence or an open Data Sync pane.

#### 7.5.1 Compatibility and envelope

V4 is a specification/profile revision, not a transport, membership or journal version bump. Keep `ONE_MESH_ONE_MISSION_V3`, XTM1, XMS2 version 2, XTP3 version 3, HELLO `v:3`, existing key derivation, Mission negotiation, native object format and head ordering byte-compatible. No new invitation or rejoin, UUID/key regeneration, or automatic legacy conversion for existing v3 memberships. Add exactly one optional top-level `pli` object to existing encrypted `TOKEN_HELLO`. No separate PLI frame or new TCP negotiation phase is required. A valid `pli.v:1` advertises this profile; an explicit `off` state advertises support without location. Older receivers may ignore it; a missing/unsupported/malformed PLI field does not reject otherwise valid base discovery or journal exchange. Before rollout, confirm actual v3 peers ignore unknown HELLO properties; where a parser rejects them, patch that parser or withhold the extension on that deployment until compatible. Never fall back to plaintext, alternate group or unencrypted discovery for PLI. Unmarked/legacy Meshes do not acquire v4 authorization. Legacy TAK Rig flat PLI fields are not the normative v4 contract; do not infer mappings, validity or consent from them. Audit and coordinate transition explicitly; absent v4 profile means PLI unsupported/unconfirmed, not absence of an EUD.

#### 7.5.2 Wire schema (normative)

Example decrypted HELLO (test-only synthetic identity and coordinates; JSON key order not significant):

```json
{"type":"TOKEN_HELLO","v":3,"groupId":"11111111-2222-4333-8444-555555555555","origin":"test-eud-a","callsign":"TEST-A","team":"Cyan","directPeerPort":42421,"instanceId":"aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee","sentAt":1795636800000,"meshModel":"ONE_MESH_ONE_MISSION_V3","pli":{"v":1,"seq":"42","state":"valid","fixTime":1795636799000,"lat":34.0,"lon":-118.0,"hae":120.0,"ce":8.0,"course":90.0,"speed":0.0,"role":"Team Member"}}
```

| Field within `pli` | Type / constraint | Semantics |
|---|---|---|
| `v` | JSON integer exactly 1 | PLI profile version |
| `seq` | Canonical decimal string, 1 through 9223372036854775807; no leading zero, sign or whitespace | Monotonically increasing presence sequence for `(meshId, origin)`; independent of journal sequence |
| `state` | `valid`, `unavailable`, `off` | Authoritative source confirms a usable fix, source has no currently confirmed fix, or transmission withdrawn |
| `fixTime` | Integer Unix UTC milliseconds, 1–253402300799999 | Timestamp of actual source fix, not HELLO or import time |
| `lat` / `lon` | Finite JSON numbers, [-90,90] / [-180,180] | WGS84 decimal degrees |
| `hae` | Optional finite JSON number, -12000 to 1000000 | Metres above WGS84 ellipsoid; omit when unknown or only unconverted MSL available |
| `ce` | Optional finite JSON number, 0 through 1000000 | Horizontal accuracy in metres as provided by source; no invented confidence level |
| `course` | Optional finite JSON number, 0 inclusive to 360 exclusive | True course/heading degrees clockwise from true north; omit if unknown or reference cannot be converted |
| `speed` | Optional finite JSON number, 0 through 10000 | Metres/second; zero is valid |
| `role` | Optional UTF-8 string, at most 80 Unicode characters and 320 bytes, no controls | Native role label; unknown role uses neutral display fallback |

`valid` MUST carry `fixTime`, `lat`, `lon`. Optional unknown values are omitted, not sentinel numbers, zero substitutions, strings or null. `unavailable` and `off` MUST omit all location fields including `fixTime`, altitude, accuracy, course and speed; role MAY be omitted. In those states no new coordinates are asserted. Callsign, team, identity and instance are inherited from the enclosing HELLO, never a second independent UID or group inside PLI. Validate enclosing `meshModel` exact match before consuming PLI. Reject duplicate JSON keys, booleans masquerading as integers, NaN/Infinity, wrong types, impossible values, unexpected coordinate-bearing fields in non-valid state. Unknown non-coordinate fields may be ignored after bounds checks; do not reflect them into outgoing packets. Decode seq with exact integer arithmetic (Java/Kotlin long, Python int, browser BigInt or decimal comparison; never JS Number). Sequence exhaustion is an explicit error, never wrap. Do not invent coordinates for a server, contacts or GPS unavailable devices. Zero lat/lon is valid when the real provider reports it; never use 0,0 as unknown.

The enclosing XMS2 datagram cap remains 1200 bytes total (21-byte AAD header + 12-byte IV + ciphertext + 16-byte tag = maximum 1151 plaintext bytes). Serialize compact UTF-8 JSON and measure bytes before encryption. Omit optional PLI fields in order role, course, speed, ce, hae as needed; do not truncate identifiers, change the fix, or split HELLO. If the required fields still cannot fit, send ordinary bounded HELLO without PLI and report a local PLI size error; never misreport `off` or `unavailable` to conceal serialization failure. Preserve existing discovery rate and resource limits. PLI payload is encrypted separately per enabled Mesh key.

#### 7.5.3 Consent, lifecycle and source validity

- Independent per-Mesh setting **SHARE MY LOCATION**, default OFF on new memberships and on v3-to-v4 upgrade unless previously explicit, equivalent consent for that exact Mesh is verified. Make the intended audience visible. Enabling sharing does not automatically enable TAK Gateway/OTS sharing or any other Mesh. Receiving/displaying PLI does not opt the receiver into transmitting. Respect Android location permission, background permission and system privacy settings; do not bypass them. Never advertise browser GPS or server IP geolocation automatically.
- Transmit only self position from the actual host's authorized GPS/location source, never a remote map marker, synthetic default, selected map point, or cached location masquerading as a new fix. Stationary EUDs may repeatedly report the same coordinates and original fixTime while their provider confirms the fix remains usable. A fresh timestamp MUST correspond to a real source fix, not a heartbeat. A cached fix alone is not a provider confirmation. When the provider reports loss of validity, permissions are revoked, or the host cannot establish continued validity, use `unavailable` if consent remains enabled; use `off` when consent is disabled. Source-specific validity checks may reflect actual provider health and documented sensor behavior; do not use a universal few-second age cutoff to mark a confirmed stationary fix invalid.
- Recommended operational defaults: moving updates no faster than every 2 seconds, stationary heartbeat every 10 seconds, immediate wake for first fix, state change or significant movement subject to bounded rate limits. Send current state periodically even when coordinates do not change. Intervals are configurable local scheduling defaults, not wire validity limits. Preserve ordinary discovery/reconciliation cadence; PLI-only heartbeat activity MUST NOT force TCP journal sessions every 2 seconds. Coalesce, jitter and rate-limit across memberships; suspended apps may be unable to emit on time and must not claim otherwise.
- When consent is turned off, send `off` promptly and periodically on subsequent enabled-Mesh HELLOs. On graceful pause or leave, best-effort final `off` before stopping scoped traffic; never delay local privacy enforcement or claim delivery. Pause/leave cancels queued location updates and stops further transmission on that Mesh. Offline peers may not receive withdrawal; there is no remote erase or delivery guarantee. Resume sends only the current consent/source state, not queued historic fixes. Disabling map visibility affects local display only, not consent or network participation. Local leave removes the scoped PLI overlay/cache; other scopes stay intact.
- No relaying, store-and-forward of another peer's PLI, checkpoint entries, historical path tracking, or auto publication into journals. A later joining peer receives the origin's current heartbeat if reachable, not a location archive from a third peer. TAK Map is an always-on receiver, not an impersonating relay.

#### 7.5.4 Ordering, replay and identity

Authenticate XMS2 GCM and validate membership/model, generation, origin, instance and bounds before applying any PLI. Presence is scoped to `(meshId, originUid)`; instanceId helps diagnostics, not a reset of identity or sequence. Shared-key authentication proves membership only, not hardware identity or a truthful GPS fix. A HELLO is not an authenticated XTP3 session or journal ACK. Keep separate connection and sync status.

Sender MUST maintain a crash-safe monotonic PLI sequence per Mesh and stable origin across restarts, toggles, pause/resume and same-ID rejoin. Reserve durable ranges before use if optimizing writes; unused gaps are permitted, no reuse, no contiguous-high-water requirement. Allocate a new seq for each newly emitted PLI heartbeat or state, including `off`; retransmission of identical packet may reuse its original seq but MUST NOT refresh receiver presence. No journal Lamport clock/opId/sequence changes. If counter lineage cannot be recovered after reset/restore, stop sending PLI until safe recovery of a higher counter is established or a new independent device UID is provisioned under existing identity rules; never reset silently. Protect sender counters from backup rollback.

Receiver MUST persist the highest accepted PLI seq per scoped origin, with state and retained fix in one atomic transaction or equivalent crash-safe scheme. Reject older/equal sequence without refreshing fix, reachability or PLI timestamps. For equal sequence with inconsistent content, record sanitized integrity diagnostic and reject; no journal quarantine/ACK side effect. A newer `off` removes displayed/cache coordinates and persists withdrawal watermark, so a replay cannot resurrect an old location. A newer `unavailable` preserves the last valid fix but records source unavailable. A newer valid fix replaces the displayed fix only if consistent with source identity and time; if clock regresses substantially, flag timestamp anomaly rather than silently treating an older timestamp as live or discarding the new state indefinitely. Seq is authoritative for state ordering; fixTime and sentAt are advisory time evidence. Do not order by wall clock, process instance, arrival order or GPS movement. Use receiver monotonic arrival of newly accepted valid PLI seq for freshness, subject to the time-uncertainty checks below and the mandatory 120-, 300- and 1200-second thresholds in Section 7.5.5. Receiver restart restores prior retained position as last known/unconfirmed until a new accepted valid heartbeat; never synthesize freshness from loading storage. Unknown/missing PLI does not clear existing watermark, imply withdrawal or advance freshness.

A captured authenticated datagram with a sequence the receiver has never seen may still be delayed/replayed, especially after first enrollment or loss of receiver state. UDP shared-secret presence cannot prove real-time liveness against that case or dishonest members. Use sentAt/fixTime and direct peer evidence to flag apparent delay or clock skew, display uncertainty, and never claim cryptographic proof of current location. Do not require a synchronized wall clock for ordinary acceptance or let a future timestamp extend monotonic reachability indefinitely. Do not equate base discovery replay with a new PLI heartbeat. Keep receiver watermarks after local cache hide/clear while membership remains authorized; explicit local leave ends access, keep only protected non-location ordering metadata where needed for safe same-ID rejoin. Never silently restore previously withdrawn coordinates from backups.

#### 7.5.5 Validity, freshness and retention (critical v4 requirement)

**Mandatory PLI stale threshold at 120 seconds, validity expiration at 300 seconds, and map-marker removal at 1200 seconds; no automatic erasure of last-known coordinates due solely to age.** Do not use the previously proposed 15-second stale / 60-second removal rule, short CoT stale timers, journal TTL or peer table eviction. At five minutes, the marker becomes invalid but remains visible as an explicitly invalid last-known position. At twenty minutes, remove it from the normal EUD overlay and retain its last-known coordinates separately for explicit historical reference. This is local display-state expiration, not a remote withdrawal or journal deletion. Distinguish three independent concepts: last source-reported fix validity, peer/PLI reachability, and displayed position confidence. A stationary peer with a confirmed valid fix stays current across repeated heartbeats with unchanged coordinates or fix timestamp. Packet loss, sleep, temporary link failure and absence of movement never generate REMOVE or clear a retained fix.

| Evidence/state | Display | Retained coordinates |
|---|---|---|
| Newly accepted valid heartbeat, age less than 120 seconds and no detected time uncertainty | Current (source-reported) | Latest valid fix |
| A few missed heartbeats, no explicit loss | Keep current if age is less than 120 seconds and no explicit invalidity or uncertainty; show age if requested | Retain |
| No newly accepted valid PLI heartbeat for 120 to less than 300 seconds | Stale — last known; offline only if independent peer evidence indicates unreachable | Retain |
| No newly accepted valid PLI heartbeat for 300 to less than 1200 seconds | Invalid — last known; visibly invalid marker remains, regardless of peer reachability; not a usable live position | Retain |
| No newly accepted valid PLI heartbeat for 1200 seconds or more | Invalid — removed from normal map overlay; peer roster and explicit last-known details remain | Retain for explicit historical reference |
| Explicit peer disconnect or receiver restart with cached fix | Last known — offline / unconfirmed, subject to the same 120-, 300- and 1200-second boundaries; if elapsed age cannot be established after restart, treat as invalid and hide from normal overlay until refreshed | Retain |
| New `unavailable` | Last known — GPS unavailable, or no position if no prior fix; at 300 seconds since last valid confirmation, invalid; at 1200 seconds remove from normal overlay | Retain |
| Peer reachable through ordinary HELLO but PLI not refreshed for 120 to less than 300 seconds | Stale — last known; peer may still be online | Retain |
| New valid heartbeat after outage | Update same marker; clear offline/unconfirmed state where evidence permits | Replace with actual fix |
| New `off` | No Mesh position marker; peer may remain visible in roster | Clear coordinates and keep withdrawal watermark |
| Local leave, explicit local clear, or authorized retention policy | Remove only affected scope | As authorized; no journal operation |

**120 seconds (120,000 ms) for stale, 300 seconds (300,000 ms) for invalid and 1200 seconds (1,200,000 ms) for map-marker removal are mandatory, non-configurable cross-app PLI thresholds.** For an otherwise confirmed valid position, measure elapsed monotonic time since the last newly accepted valid PLI heartbeat: current at less than 120 seconds; stale at 120 seconds through less than 300 seconds; invalid but visible at 300 seconds through less than 1200 seconds; invalid and removed from the normal map overlay at 1200 seconds or more. Invalid positions MUST NOT appear as ordinary current or stale EUD map markers, participate as eligible live positions in source fusion, or be used as valid live locations for navigation or spatial decisions. An invalid marker may serve only as a clearly marked last-known visual reference, and must not displace a current or stale eligible source. Keep the peer roster entry and last-known coordinates for explicit historical inspection after map removal (any explicit historical display must be clearly marked invalid). A newly accepted valid provider-confirmed heartbeat restores eligibility where time evidence permits. Persist sufficient receiver timing evidence to enforce these thresholds across restart and sleep; use elapsed time including suspension, never reset age on restart, and treat indeterminate elapsed age as invalid and hide the marker until refreshed. Ordinary HELLO, duplicate/replayed packets, invalid PLI and cached data alone MUST NOT reset this timer. A newly accepted valid heartbeat with actual provider confirmation can refresh a stationary position without changing its coordinates or original fixTime. Explicit GPS loss, withdrawal, disconnect or restart uncertainty are handled immediately as separate states, not delayed until the stale threshold. Staleness, invalidity and timed marker removal MUST NOT delete retained historical coordinates, generate a journal operation or by themselves mark the peer offline. A transport disconnect alone is not proof of GPS loss. Display last-fix timestamp and time since last accepted valid PLI heartbeat distinctly; the latter governs all three thresholds. Do not silently label an offline coordinate as current. An operator may intentionally hide last-known markers or clear locally retained coordinates; neither action changes remote sharing or journal state. Default retention is one latest valid fix per peer/scope, not a trail; protect it at rest using app-appropriate storage/access controls, no raw coordinates in diagnostics, telemetry or ordinary backups. Any explicit retention policy must be visible and scoped, never an implicit short TTL. Bounded cache quotas MUST report capacity exhaustion honestly; do not silently evict an existing retained position solely because it is old. Protect ordering watermarks, enforce bounded roster/admission and avoid storing unbounded new identities. For local hide, keep independent visibility preference and do not refresh it from incoming packets.

#### 7.5.6 Map projection and status

Use a dedicated read-only EUD overlay/registry, independent of native Mission point and contact SEND objects. Preserve UID/source provenance; use a display-only namespace when required by the host, never rewrite authoritative CoT or journal IDs. Show native callsign/team/role, position, optional heading/accuracy/speed and altitude, source Mesh, fix time and reachability status. Unknown icon/role or absent optional fields do not make a valid position unsynced. Distinguish current, stale/last known, invalid, GPS unavailable, and no position with text and appropriate visuals; display invalid last-known markers distinctly from 300 to less than 1200 seconds; remove them from the normal overlay at 1200 seconds and allow explicit historical inspection thereafter; no fabricated position. Keep the peer roster visible even without coordinates. Provide an independent PLI visibility toggle per Mesh if practical; MAP OFF hides that Mesh's projections including its PLI without stopping transport. Never show the local EUD twice.

For one origin in several authorized Meshes, retain independent scoped caches, consent, and watermarks. Coalesce to one visible EUD when displaying multiple scopes, list authorized sources, choose current valid source first, then eligible stale/last-known sources, then a clearly invalid display-only last-known source only if no eligible source is available and its age is below 1200 seconds; never select an invalid source as a usable live fix. Use a documented deterministic tie-break (local receive recency then stable scope identity; no cross-Mesh sequence comparison). Gateway/OTS and Mesh source fusion is display-only, using confirmed same native device UID, never callsign alone. When one source is withdrawn or hidden, retain other eligible sources; stale Mesh data MUST NOT overwrite a current Gateway/OTS position. Do not infer identity from UID alone for untrusted sources or let a PLI marker overwrite an independently created Mission object with the same UID. Local delete/hide of PLI is not a shared deletion or an instruction to stop another EUD's GPS. No automatic export to OTS, TAK Gateway, other Meshes, journal, or external tracking endpoint.

#### 7.5.7 Application obligations

- **XTAK Data Sync:** use actual host self-marker/location APIs, validate permissions and source fix validity, avoid core changes unless proved necessary. Integrate scoped send/receive with TokenMeshManager lifecycle, publish overlay via host-safe UI-thread APIs without triggering native map-object send/edit/delete hooks; never register PLI as a Mission SEND recipient. Keep D5.6 semantic projection fallback, original CoT fidelity, deterministic Mesh head election and native deletion handling intact.
- **TAK Rig:** audit existing optional flat PLI serializer and peer directory, adopt exact v4 profile and source validity/consent, keep current self marker and route/navigation UI. No old field guessing or double transmission of legacy coordinates that bypass new consent/withdrawal. Use existing Android background policy; report limitations.
- **TAK Map:** background service receives/validates/cache positions even while all browsers are logged out; no requirement for OTS. Serve authorized, scoped PLI via existing authenticated HTTPS map/status API or event stream, no keys, no unauthenticated exposure, no new browser-side UDP sockets. A reconnecting browser receives current scoped snapshot with correct offline/last-known/invalid status; browser logout must not stop service or invalidate cache. Keep per-user display preferences separate from server-wide membership and consent. Headless receive-only mode MUST work and advertise `off` without coordinates. A browser's location must not be represented as server EUD location; browser EUD participation would require separately approved unique origin/consent architecture.

#### 7.5.8 Normative PLI acceptance tests

Run on every implementation and every pair (Rig↔Map, XTAK↔Map, Rig↔XTAK) and all three together. Tests are planned, not claimed passed. Use synthetic fixes and isolated test memberships.

| ID | Required result |
|---|---|
| P01 | v3 peer ignores supported additive field, unchanged object exchange; absent/unknown profile produces no fake PLI; no new invite/model/key |
| P02 | Real valid fix round-trips exact WGS84, optional units and source timestamp; absent optional fields remain unknown; headless server receives without fake position |
| P03 | Stationary EUD for 30+ minutes, repeated same coordinates/fixTime with provider confirmation: marker stays current, no object journal entries |
| P04 | Drop packets for 5, 15, 60 and 119 seconds: otherwise confirmed position stays current. At exactly 120 seconds without newly accepted valid PLI, mark stale/last known, even if ordinary HELLO continues; at 299 seconds remain stale, at exactly 300 seconds mark invalid but retain a visibly invalid last-known marker, at 1199 seconds retain that invalid marker, and at exactly 1200 seconds remove it from the normal overlay. Duplicates do not refresh any timer. After hours offline retain last-known coordinates only for explicit historical reference. Newly accepted valid provider-confirmed heartbeat restores current status and the same EUD identity when time evidence permits. |
| P05 | GPS loss while peer online: retained last known marked GPS unavailable; permission loss and consent disable stop new coordinates; reacquisition updates same marker |
| P06 | Off/withdrawal with newer seq clears coordinates; duplicate/reordered prior valid packets cannot resurrect; loss of off packet never falsely claims remote erase |
| P07 | Restart receiver/server: retained location marked unconfirmed and subject to original elapsed-age boundaries, or invalid and hidden if elapsed age cannot be established; verify restart at 299, 300, 1199 and 1200 seconds; watermarks survive; restart sender/new instance uses higher seq; replay does not refresh freshness |
| P08 | Timestamp skew, future time, rollback, delayed packet and no synchronized clock: sequence/state correct, uncertainty truthful, no perpetual live state |
| P09 | Two Meshes, same UID, distinct keys; isolated state; disable/pause/leave one, other continues; no cross-scope or Gateway leakage |
| P10 | Gateway and Mesh same confirmed UID: one displayed EUD, provenance retained, current source preferred; invalid-visible fallback never displaces eligible source; at 1200 seconds remove only expired source projection, retaining other eligible sources; unrelated Mission object with same UID unaffected |
| P11 | All TAK Map users log out; remote EUD continues sending, daemon receives updates; login restores live, stale, invalid-visible or removed snapshot with all three age boundaries enforced; APIs enforce auth and scope |
| P12 | Invalid GCM/model/UUID, malformed JSON, oversized frame, invalid number, duplicate keys, seq overflow, wrong state fields: no unauthorized PLI mutation; otherwise valid base HELLO still works for malformed extension |
| P13 | Privacy defaults off on create/upgrade, independent consent, no browser/server synthetic location, no plaintext, logs or credential exposure |
| P14 | Long-run multi-Mesh bounded fanout and storage, sleep/resume, disk failure, counter reservation/recovery, and cache quota failures: no false current status or journal regression |
| P15 | ADD/UPDATE/REMOVE, checkpoint, high-water, tombstone, SEND, native object fidelity, legacy migration and TAK Server Mission behavior unchanged by PLI |

Completion gate: document exact source baselines, wire fixtures, automated checks, live pairwise and three-way results, and background/logout tests. A PLI parser or simulated marker alone is not Full v4. Stop release on unauthorized position sharing, replay resurrection, silent last-known deletion, displaying invalid positions as eligible live EUD locations or retaining ordinary map markers beyond the 1200-second threshold, fake fix, journal contamination or cross-scope leakage. No package creation without explicit request.

**Projection regression:** Test identical native UIDs with different content in two Meshes, and with a local or server object. Toggling visibility, removing one scoped membership, or receiving a tombstone must never hide/delete/rewrite the unrelated source. Explicit export retains full native geometry and original UID. The view can represent conflicts without fabricating authority. Source-of-truth is the scoped verified journal; projected map items are not a second independent journal.

## 7.6 Normative Mesh Chat — v5 profile 1

### 7.6.1 Scope and invariants

Mesh Chat adds text messaging to the existing one-Mesh/one-Mission model. It does not create a second invitation, membership, socket owner, object namespace, location feed, or automatic network bridge. The wire model remains `ONE_MESH_ONE_MISSION_V3`; XTM1, XMS2, XTP3, HELLO v3, object records and Section 7.5 PLI remain unchanged. Chat is an independent negotiated profile (`chat.v = 1`). TAK Map is permanently receive-only for **PLI**, not chat. Headless relays can receive and forward chat without a browser or chat UI open.

MUST support plain UTF-8 text (1–4096 bytes; reject empty/whitespace-only, invalid Unicode, NUL and other C0 controls except LF/TAB). No attachments, edits, reactions, remote deletion, typing indicators, voice messages or object-journal operations in profile 1. Display as text, never HTML or executable content. Message bodies, keys, coordinates, credentials and private metadata MUST NOT appear in ordinary logs, telemetry or public diagnostics. Chat data MUST NOT be put into PLI, Mission checkpoints, CoT object exports or native map items.

Each Mesh has one Mission group conversation; direct conversations are scoped to exactly one Mesh and exactly two chat endpoints. All Chat Rooms is the existing conventional TAK broadcast conversation, **not** an implicit multicast to all Meshes. If no TAK transport is available, show unavailable; never silently redirect to Mesh. No automatic bridging across Mesh, conventional TAK, or separate server identities. Native GeoChat compatibility is a presentation/adapter concern; profile 1 is not a raw GeoChat multicast tunnel.

### 7.6.2 Endpoint identity, key trust and membership

A transport peer has the existing Mesh origin UID. A chat endpoint is an independently keyed logical participant, scoped to a Mesh. XTAK/TAK Rig normally have one endpoint per local EUD per Mesh. TAK Map MUST use a distinct endpoint per authenticated local account per Mesh; the server's transport origin can host multiple endpoints, and MUST NOT impersonate an account or disclose another account's private conversation. A relay need not own a chat endpoint. No server or browser PLI is created by chat identity. Callsigns are display strings only.

Generate independent P-256 signing and P-256 ECDH key pairs per endpoint and Mesh using a CSPRNG; never derive from Mesh secrets. Public keys are SEC1 uncompressed points (65 bytes, 0x04 || X || Y, 32-byte big-endian coordinates each); validate curve membership and reject invalid/infinity points. `endpointId` = lowercase SHA-256 hex of the signing public key bytes. Keys are immutable for that endpoint. An independently generated replacement signing or encryption key MUST create a new endpoint (new signing key); never silently substitute keys or reuse old endpoint IDs. Keep prior keys for authorized local history/decryption where securely possible; lost keys cannot recover prior ciphertext. Explicitly verify replacement fingerprints; do not auto-reroute pending messages to a replacement. No automatic cryptographic revocation is provided by shared Mesh credentials; compromised membership requires existing membership remediation/new Mesh and keys as appropriate.

Endpoint announcements (`key` records below) bind Mesh UUID, endpointId, claimed transport origin, callsign and both public keys by a self-signature. A valid signature proves key possession, not ownership of a human name/UID. Group-secret authentication only proves group membership. Pin key records per (meshId, endpointId), reject conflicting immutable key records, and present distinct endpoints for equal callsigns. Initial direct messaging MUST require user verification of the peer fingerprint through an independent trusted channel (QR or comparison of full fingerprint); until verified show key unverified and do not send private plaintext or downgrade to group encryption. Fingerprint is SHA-256 of ASCII `TMS5-FP` + 0x00 + 16 binary Mesh UUID bytes + signing pub + encryption pub, displayed as 64 hex characters or QR containing those exact values. Show claimed origin and fingerprint to operator; do not trust a relay assertion of identity. Receiving an unverified signed DM may retain ciphertext but MUST NOT display plaintext or issue delivered/read receipts until verification and authorization succeed. Group sender trust is labeled unverified until pinned/verified; no claims of human identity based on shared membership. A local explicit block suppresses that endpoint's presentation and private sends without changing object membership. Never export private keys or credentials via plugin API. Protect private keys at rest using OS-backed key protection where supported; for Android 21 compatibility, an encrypted private-key store protected by platform credentials is permissible, with no plaintext backup. Document actual protections and limits, not hardware-backed claims without evidence.

### 7.6.3 Canonical records and wire encoding

All chat JSON uses UTF-8, strict RFC 8785 JSON Canonicalization Scheme (JCS), no duplicate keys, no floats, safe integer range 0..9007199254740991, valid Unicode scalar strings, and exact case-sensitive field names. UUIDs canonical lowercase hyphenated; SHA-256 IDs lowercase 64 hex chars; binary fields use RFC 4648 standard base64 with required padding, no whitespace (decode then canonical re-encode). Unknown profile versions rejected independently of objects. Profile 1 bodies have exactly the fields specified below (no unnegotiated extensions). Envelope:

```json
{"body": {"v":1,"kind":"key","meshId":"<uuid>","endpointId":"<64hex>","origin":"<transport UID>","callsign":"<display>","signPub":"<b64>","encPub":"<b64>"},"id":"<64hex>","sig":"<b64>"}
```

`id = hex(SHA256(UTF8(JCS(body))))`; signature = ECDSA P-256 with SHA-256 over ASCII `TMS5-SIGN` || 0x00 || UTF8(JCS(body)). Encode signature as fixed 64 bytes r||s (32-byte unsigned big-endian integers), require 1 ≤ r,s < curve order and low-S (s ≤ n/2); normalize generated signatures. Do not hash twice with SHA256withECDSA. Verify ID, signature and scope before durable admission. Key records self-verify; other records verify against pinned key announcement, bounded pending-key quarantine if announcement not present. Signature variations for identical body/ID are duplicates, not distinct records. `origin` maximum 128 UTF-8 bytes, callsign max 96. Key announcement callsign is initial identity metadata, not a mutable directory; later signed messages carry current display callsign. Treat conflicting key announcements for same endpoint as quarantined, never replace a pinned key silently.

Message body (exact keys):

```json
{"v":1,"kind":"msg","meshId":"<uuid>","endpointId":"<sender>","seq":1,"createdAtMs":1760000000000,"callsign":"<sender display>","audience":"group","conversationId":"m:<uuid>","recipient":null,"payload":{"text":"Hello"}}
```

For DM, `audience="direct"`, `recipient` = recipient endpointId, `conversationId="d:<mesh UUID>:<lexicographically smaller endpointId>:<larger endpointId>"`; payload = `{"epk":"<b64>","iv":"<b64>","ct":"<b64>"}`. Group conversation ID exactly `m:<mesh UUID>`, recipient null, payload text only. Self-DM prohibited. Sender must be locally authorized for that scope; any peer may relay verified signed records, preserving byte-equivalent body and ID, without changing sender. `seq` is strictly increasing per (meshId, endpointId) for both msg and receipt, begins at 1, durable reservation before use, gaps permissible. Never reuse sequence after crash/restore; if watermark cannot be established, create new endpoint. Different body at same (meshId, endpointId, seq) is a fork: quarantine conflicting records, expose integrity diagnostic, never resolve via object-head rules. Timestamp is UTC epoch ms, informational, not authentication, expiration or replay authority. Stable history display sort `(createdAtMs, endpointId, seq, id)` ascending; preserve late arrivals and do not claim causal order across clocks. Message id = envelope id. Never overwrite an accepted message body. Local send retry uses the same saved body/id, not a fresh sequence.

Receipt body (exact keys):

```json
{"v":1,"kind":"receipt","meshId":"<uuid>","endpointId":"<acknowledging endpoint>","seq":2,"createdAtMs":1760000001000,"messageId":"<msg id>","to":"<original sender endpoint>","status":"delivered"}
```

`status` is `delivered` or `read`. Validate original message, sender, conversation and recipient eligibility before applying. For DM only intended recipient can acknowledge. Group acknowledgment from an authorized endpoint other than sender that actually received the group message is admissible; group membership is not a certified roster. Receipts are signed, may be relayed, and are metadata (not encrypted content); they reveal message relationship to authorized Mesh members. Read implies delivered; delayed lower statuses do not downgrade; replay idempotent. Unknown message references may be held in a bounded pending-reference queue and never change another message. No acknowledgment generated by mere ciphertext caching or PLI discovery.

### 7.6.4 Private-message encryption

Encrypt every direct message for exactly one verified recipient. Sender creates fresh ephemeral P-256 key and random 12-byte IV for each new message. ECDH shared secret Z is 32-byte big-endian x-coordinate, left-padded as needed; validate ephemeral and recipient points. `header` = entire message body excluding `payload`; `headerBytes = UTF8(JCS(header))`. `salt = SHA256(ASCII("TMS5-DM-SALT") || 0x00 || binaryMeshUUID)`; `info = ASCII("TMS5-DM-KEY") || 0x00 || headerBytes || ephemeralPub || recipientEncPub`. HKDF-SHA256 (RFC 5869) derives 32-byte AES key from Z, salt and info. Encrypt raw UTF-8 text with AES-256-GCM, IV above, AAD `ASCII("TMS5-DM-AAD") || 0x00 || headerBytes || ephemeralPub || recipientEncPub`; ciphertext includes 16-byte tag. Sign the complete body including ciphertext as in 7.6.3. Verify signature, addressed recipient, pinned key and membership before decrypting; reject failed tag and malformed text. Sender retains plaintext only in protected local history; relays and other recipients see ciphertext and routing metadata, not DM text. Never send plaintext DM through native CoT, group payload, logs or IPC diagnostics. No automatic fallback, no ephemeral-key reuse, no claim of forward secrecy against compromise of static recipient encryption key. This design is proposed profile 1, not a formally reviewed cryptographic protocol; independent security review and cross-language vectors are release gates. Group text is protected in transit by existing authenticated session encryption and access-controlled local storage, but visible to authorized Mesh members/relays. New members of the same Mesh may receive retained group history; clearly disclose this on join. DM ciphertext may be replicated to authorized relays, with access to content restricted to verified recipient and original sender's local history. No private history sent to newly created replacement endpoint.

### 7.6.5 Capability negotiation and exact exchange order

Optional HELLO hint `"chat":{"v":1}` (only if enabled and usable); if total encrypted datagram would exceed 1200 bytes omit chat hint first, preserve normative PLI behavior. HELLO alone never authorizes chat. Existing secure XTP3 PING/PONG and MISSION_OPEN/ACCEPT remain mandatory. Add `"chat":{"v":1}` to MISSION_OPEN only when both local engine and peer hint support profile; echo exact object in MISSION_ACCEPT only when both sides support it and membership is enabled. Missing/mismatched capability means no chat phase; object transfer proceeds unchanged. Do not infer capability from product version. Validate older peer parser before enabling new negotiation on real builds. Never send chat frames to an unnegotiated peer. For both sides that mutually negotiated, finish all existing object frames including CLIENT_ACK_DONE before any chat frame; extend both endpoints' session lifecycle to keep socket open after that final acknowledgment. Object success remains success if chat phase fails. Chat must also run on periodic sync even when object journal has no changes. One session/lease owner, one writer, no competing sockets or separate discovery. Bound extra phase and retry independently; prioritize object sync, pause/leave cancels both.

Chat phase uses existing encrypted JSON records; all messages include `type`, `v:1`, `meshId` matching session and negotiated profile. No additional encryption framing or new port. Client sends inventory, server requests, client sends records, server acknowledges; then reverse. Exact half-cycle:

1. `CHAT_INV` with `after` (empty string or last examined ID), `ids` (sorted unique 64hex IDs, at most 128, strictly greater than after), `end` boolean; an empty page is allowed only with end=true. Sender inventories durable admissible records in ascending ID order. Cursor is per local mesh/peer/direction, a scan hint only, never proof of delivery. Scan may use a live index; repeat from start after end, so inserts behind cursor are eventually discovered. Use round-robin bounded scans to prevent starvation. Keys are records too; out-of-order dependents require bounded pending-key queue or retry on a later scan.
2. `CHAT_WANT` with `ids` subset of that page, in page order. Request unknown or not-yet-admitted records (or unresolved dependencies). Receiver may decline due to quota, no capability, membership or local policy; never assert stored for rejected records.
3. For each requested ID in order, `CHAT_RECORD` with `record` envelope, or `CHAT_MISSING` with `id` if no longer available. No unsolicited records. Each record independently verified and durably committed before acknowledgment; partial successes allowed.
4. `CHAT_ACK` with `results` array of `{id,result}` for every requested ID, same order; result one of `stored`, `duplicate`, `deferred`, `rejected`, `missing`. `stored` and `duplicate` mean durable verified record available, not delivery to intended recipient. If a process crashes before commit, never acknowledge stored. ACK must match current page; cannot be used as proof of end-user delivery. A sender may advance scan cursor after well-formed ACK; restart scans periodically, including deferred IDs. Rejected/missing IDs do not become delivery acknowledgments.

After client half-cycle, reverse roles for one half-cycle (server inventories, client wants, server records, client ACK); client sends `CHAT_DONE`, server echoes `CHAT_DONE`, close normally. Every frame uses common fields above; no extra fields in profile 1. Abort only chat phase on unexpected frame, timeout, malformed bounds or membership generation change, close session; already committed records remain. Retries bounded by existing backoff, immediate wake on new outbox work, no busy loop. Per session maximum 128 records per direction, individual canonical envelope ≤16 KiB, total chat application JSON ≤2.5 MiB per direction, phase deadline 15 s (monotonic; close if exceeded), no compression/chunks. Inventory/ACK bounds enforced before allocation. Regular sessions may make incremental progress; never claim completeness after one page. Persist scan progress if useful; lost cursor starts from beginning, never loses data. Rate-limit per peer and membership and prioritize object traffic. Profile 1 receivers may store and forward across multiple hops; never forward across Mesh UUIDs even for the same endpoint/name.

### 7.6.6 Durable stores, delivery and lifecycle

Separate durable record store, identity pins/keys, local history, outbox and receipt index from object journal and PLI registry. Default retain history without age-based deletion; require configurable quota and disk reserve (recommended 128 MiB per Mesh plus 64 MiB reserve, bounded pending dependencies 256 records/4 MiB per Mesh, 1024 endpoint records per Mesh; expose limits). Never silently evict unacknowledged messages or keys; fail new admission clearly if exhausted, retain object sync and PLI. Local operator clear history hides/removes local plaintext as appropriate while retaining dedup watermarks and signed records needed for authorized relay; distinguish local clear from deletion of messages on other devices. Explicit relay purge may remove records only with warning of lost offline-delivery ability; no guarantee if all copies purged. No object compaction/summary may retire chat records. Encrypt protected local storage, access control and backup policy; do not put private keys/text in routine backups, provide explicit protected backup only. No promise of indefinite delivery if no authorized peer retains a copy. Ordinary logs contain counts/error codes only.

Outgoing local state: `Pending` after durable local acceptance; `Sent` only after at least one other authorized peer's durable stored/duplicate acknowledgment; `Delivered` only after verified intended recipient delivery receipt; `Read` after verified read receipt. `Failed` means local rejection or explicit terminal failure, not simply offline; retryable network failures stay pending/sent with reason. Incoming delivery receipt only after authenticated message is decrypted (if DM), durably committed to recipient-accessible conversation and native/UI delivery queue committed; relay caching does not qualify. Read receipt only after explicit view/read action, never polling, background receipt, or tab preload. Read receipts configurable per endpoint (default ON); delivery receipts mandatory for recipient-capable clients. For group, show counts of unique acknowledging endpoints and known recipient snapshot at send (local metadata, not authoritative full Mesh roster); never label entire room delivered/read based on one ACK or a known subset. Later joining endpoints may acknowledge group history; report separately, no change to original denominator. Relay does not issue recipient receipts unless also actual intended endpoint. Persist receipt state and retry idempotently across restarts.

Membership pause/leave or permission loss immediately stops new sends, receive/admission and relay for that scope, cancels queued work, removes native eligible destinations; history remains read-only by policy. Resume same authorized membership restores pending work/sequence without reenrollment, subject to still-valid keys and consent. Leaving does not erase remote copies or revoke shared group key; rejoin must revalidate key/identity and generation. Unloading Mesh Chat does not stop Data Sync object/PLI; Data Sync may keep already admitted relay data, but stops advertising chat and exchange unless explicit relay-only policy remains enabled. If Data Sync unavailable, native chat remains accessible and Mesh destinations fail closed, no fallback; locally saved pending entries and history survive, retry only upon valid reattachment. TAK Map server owns background chat workers, persists before HTTP success, continues without browser login; browser sessions authenticate actor, account-specific endpoint and authorization on every operation; do not accept client-supplied sender UID as authority. Group history available only within authorized membership policy; DM plaintext only for corresponding local account endpoint. No account cross-read via global API, backups or event streams.

### 7.6.7 Application/UI and native adapters

TAK Map: floating, draggable, resizable, collapsible Chat widget, no fullscreen overlay; map remains usable. Header retains unread total when collapsed. Persist position, dimensions and tabs per account; responsive bounds. Horizontally scrollable tabs automatically populate from conventional TAK broadcast (All Chat Rooms pinned first), authorized TAK Server Missions (where server supports actual conversation routing), Token Mesh Missions and individual contacts/history. Distinct scoped IDs for same name and separate network-specific contact destinations, visibly indicate source; white messages icon for All Chat Rooms, light-blue flag for Missions, green user icon for individuals regardless of team. Incoming messages do not switch active tab or steal focus. EUD details CHAT action opens correct authorized direct tab; never choose transport by callsign. Native TAK GeoChat conventional adapter supports `b-t-f`, `__chat`, `chatgrp`, `remarks`, message/conversation IDs and supported receipts over existing authenticated TAK connection; verify actual server routing/mission availability, do not invent a Mission chat capability. Persist conventional chat separately by server/account scope. A persistent server receiver uses authorized credentials, not browser login lifetime. No automatic cross-transport bridge.

XTAK: separate optional **Mesh Chat** plugin, package `com.crosstak.xtak.plugin.meshchat`, initial 0.1.0/vc1 proposed. Data Sync remains sole Mesh transport and membership owner. Mesh Chat uses native chat UI, not duplicate message composer. Compact management pane (enable, dependency status, scoped conversations, pending count, read-receipt toggle, Open Chat); approved white 48dp vector `ic_mesh_chat_v2.xml` (no reception bands, transparent exterior, no protrusions). Scoped native contact/chatroom IDs must be stable and distinct from ordinary TAK contacts. Keep native conversation history and unread notifications; native outgoing/receipt routes must pass a fail-closed host hook before any external dispatch. Native chat integration must follow the companion API contract (Appendix C). No raw Mesh credentials, private keys or duplicated listener sockets. TAK Rig: equivalent integrated service and conversation identity, no second invitation; existing native/legacy chat extensions must not send unnegotiated frames or mix stores. Existing conventional chat behavior unchanged.

### 7.6.8 Mandatory v5 acceptance and release gates

| ID | Test | Required result |
|---|---|---|
| C01 | v3/v4 peer with no chat profile | Existing object/PLI exchange unchanged, no CHAT frames |
| C02 | Mutual negotiation and mismatched/missing echo | Chat only after exact authenticated mutual agreement and object ACK |
| C03 | Java/Kotlin/Python canonical bytes, IDs, signatures and ECDH/HKDF/GCM vectors | Identical verification/decryption; malformed and noncanonical inputs rejected |
| C04 | XTAK ↔ TAK Map ↔ TAK Rig and XTAK ↔ XTAK | Native conversation, group and verified DM both directions, no OTS |
| C05 | Offline recipient, headless TAK Map, browser logout/reboot | Durable relay then recipient delivery; no false receipt |
| C06 | Multi-hop, late insert behind cursor, interrupted page, lost ACK | Eventual retry and dedup, no lost admitted record |
| C07 | Concurrent sends / duplicate / fork / restart | Stable IDs, durable sequence, quarantine fork, no double native history |
| C08 | Wrong Mesh/key/recipient, modified ciphertext/signature, unverified key | Reject/hold safely; no plaintext downgrade |
| C09 | Group member relay inspecting DM | Only ciphertext/metadata, no recipient text |
| C10 | Key replacement, missing keys, restored backup | No silent trust change or seq reuse; reverify replacement |
| C11 | Delivery/read ACKs, offline/failed paths | Honest status, read policy, per-recipient group counts |
| C12 | Same-name Missions and contacts across networks | Independent stable tabs and destinations, no cross-network leak |
| C13 | Native main/alternate send, group expansion, all-chat, delivery/read receipt | Mesh-only routes never conventional dispatch; conventional routes unchanged |
| C14 | Native incoming projection, retry, unread/read notification | One history entry, no loop, no conventional receipt for Mesh |
| C15 | Plugin load order, absent/unload/reload/version mismatch | Fail closed, pending/history retained, object/PLI unaffected |
| C16 | Pause/leave/resume, permission change mid-flight | Cancel stale generation; no scope leakage; safe durable recovery |
| C17 | Limits, disk full, malformed UTF-8, oversized frames | Bounded work, explicit errors, no false success, object/PLI healthy |
| C18 | Authenticated multi-account TAK Map | No private message cross-account access; background relay independent |
| C19 | Widget collapse/drag/resize, unread tabs, contact chat action | Map usable; persistent preferences; distinct icons |
| C20 | Conventional GeoChat against native XTAK and actual configured server | Standard direct/broadcast/verified supported Mission routing, no Mesh bridge |
| C21 | Android 10 and current supported Android, actual signed upgrade | Data retained; correct native UI and background behavior |
| C22 | Re-run inherited v3 and P01–P15 PLI tests | No protocol, object or 120/300/1200-second lifecycle regression |

Full v5 requires applicable v4 and all profile-1 obligations plus real cross-app tests. Relay-only/headless and endpoint roles must be explicitly reported; no certification from mocks or source inspection alone. Security review, native routing fail-closed tests, and exact wire vectors are mandatory before operational rollout. Conventional GeoChat feature is separately identified, not a requirement for serverless Mesh transport.

## 8. Security, resource and authorization policy

- One group key is one trust domain. Members can claim another device UID/callsign; shared-secret possession is not hardware/user identity proof. No fine-grained cryptographic per-user ACL is promised. Separate audiences require separate Mesh UUIDs/keys. Never log raw key/token, plaintext invitation, keystore credentials or secret-bearing URLs.
- Android: protected Android Keystore-backed credential store, durable key reference, never package real credentials. Linux: service-account-restricted protected/encrypted credential store, explicit backup/restore process, restrictive permissions. Keep browser localStorage/sessionStorage and ordinary API responses free of keys.
- Authenticate every network channel before trusting metadata/payload. Use existing bounded authenticated cryptography exactly; do not alter salts, nonce layout, transcript strings, counters or frame ordering in the name of simplifying enrollment. Validate group UUID and record scope on every layer. Fail closed on model mismatch or wrong key. No nonce reuse, downgrade to plaintext or silent cross-Mesh retry.
- Input limits: bounded JSON depth/count/length, frame and payload sizes (Section 4.6), object coordinates and native XML entity/DTD expansion disabled, sanitized file paths/names, no untrusted execution. Bound unauthenticated socket read time, retries, discovery fanout, peers, temporary files and global disk use. Record rate-limited sanitized errors.
- TAK Map: server-side authenticated APIs, HTTPS, CSRF/origin protections, existing password-change/session restrictions, role enforcement and no-cache responses for invite operations. No unauthenticated access; raw join code only through deliberate credential display/export by authorized operator. No keys in status, ordinary map payload, query string, static assets, logs or HTML caching. Apply per-Mesh authorization to every read/mutation/payload API, including legacy wrappers. Do not weaken existing login protections to make Mesh work.
- No OTS/TAK/Gateway auto-bridge, regardless of coexistence. Explicit operator publication to another destination is separate from transport and must be authorized. Voice Mesh, v4 PLI and optional direct sharing stay separate; do not leak presence or objects across memberships.
- Shared group trust limits completeness guarantees against dishonest insiders. A valid CHECKPOINT and authenticated channel are not an independent proof of remote history; preserve the verified-state rules and never claim Byzantine resistance.

## 9. App-specific implementation handoff

V6 upgrade tracking: TAK Map, TAK Rig, XTAK Data Sync and XTAK VEIL require transport work. Mesh Chat and XTAK Core require compatibility verification; direct changes only if evidence requires and separately authorized. Audit exact sources for legacy frame parsing, hardcoded payload quotas, memory materialization, checkpoint encoding and timeout behavior. The dedicated VEIL FIS-B Weather Mesh is automatically provisioned with an independent persistent XTM1 invitation; VEIL does not admit peer object changes, PLI or Chat for that membership, while other peers may communicate normally. Local rejection is not a global permission mechanism. Do not falsely acknowledge ignored data, and do not assume old clients can complete a bidirectional session when remote mutations are refused. Resolve/test this separately without silently altering v6 journal semantics.


### 9.1 TAK Rig (Android) — primary implementation work

Inspect exact latest source ZIP and live behavior before coding. Historical v2.0 source navigation (paths under `app/src/main/java/com/takrig/app/tak/`, names may have evolved): `XtakMeshSettingsStore.kt`, `XtakMeshCrypto.kt`, `XtakMeshSyncManager.kt`, `XtakMeshJournalStore.kt`, `XtakMeshModels.kt`, `XtakMeshPayloadStore.kt`, `XtakMeshKeyStore.kt`, optional directory/direct-share stores.

| Workstream | Required implementation |
|---|---|
| Settings / enrollment | Replace single group selection and secondary XMS1 enrollment with durable collection keyed by meshId. Single XTM1 creation/join; per-row actions, repeat join idempotent, explicit legacy flow. Preserve unrelated settings and Android Keystore data. |
| Manager | Context per membership; shared or correctly multiplexed UDP/TCP listeners; verify XTP3 by group UUID and model; scope leases, retries, network addresses and peer statuses. Preserve adaptive LAN/VPN discovery. |
| Journal | Reuse existing operation/payload engine with canonical missionId=meshId. Audit high-water, tie-break, compaction, checkpoint safety, scope and crash behavior. No auto server replay. |
| Data Sync / SEND UI | One row and destination per joined enabled Mesh, separate TAK Server Missions, selected scope(s) explicit; independent MAP ON/OFF, SYNC, pause/resume/leave; no hidden selected group dependency. |
| Map adapters | Preserve points/routes/areas and scoped provenance, collision handling and explicit edit/delete scope. Preserve offline maps/navigation and unrelated UI features. |
| PLI / optional chat | Implement normative Section 7.5 PLI, separately scoped and consent-controlled; audit existing flat fields, never emit unsupported direct-share frames or make PLI a Mission point. |
| Upgrade | Migrate legacy data with Section 10; preserve existing app version/application ID and signing configuration according to established handoff rules; no clear-data/uninstall requirement. |

TAK Rig acceptance must include multiple active memberships on the same phone, offline publication, reconnection with TAK Map, independent pause/leave, Android restart/background lifecycle, server and Mesh coexistence, and no regression in existing Data Sync, offline navigation, map features or Voice Mesh.

### 9.2 TAK Map (Python server + web client) — primary implementation work

Inspect the currently installed source and existing Token Mesh service/store/API/UI wrappers. Do not assume the historical i659 state, and do not reinstall or downgrade to it. Preserve current Mesh Sync access for ordinary authenticated users where the existing server policy permits it; retain HTTPS, login, password-change, origin/JSON protections and server-wide confirmation behavior. Do not introduce a Dashboard login requirement for normal authorized TAK Map Mesh use merely to implement multi-membership.

| Workstream | Required implementation |
|---|---|
| Server-side participant | Existing daemon/service or background worker owns network sockets and journal. It continues while browser closes; runs only as configured/enrolled. No UDP/TCP implementation in browser JavaScript. Reuse existing installer/service management; do not require OTS. |
| Membership persistence | Replace single server-wide enrollment with server-wide collection of independent Meshes. Stable server device UID, per-Mesh credential reference, enabled and map preferences. Retain explicit ownership/permission policy; not private browser-only groups. |
| Journal / concurrency | Durable SQLite (or existing equivalent), transactions and unique indices by Mesh+origin+seq, Mesh+opId and Mesh+kind+uid. Audit concurrent browser actions, worker locks and restart. Scope blobs and projections. |
| Sidebar / management | Retain current Mesh card placement and styling; list memberships with + Create/Join, QR image/manual fallback, name/type/status, peer/object counts, individual SYNC/MAP ON/OFF/JOIN CODE/PAUSE/LEAVE. Confirm server-wide pause/leave names and impacts before mutation. |
| Object publication | Extend current explicit SEND/Share/Mission destination chooser with enabled Meshes; use authoritative native payload, never truncated Local Data/GeoJSON as source of truth. Multi-destination commit reports independently. |
| Map state | Project verified heads into current map layer system, scoped by Mesh ID. Per-user local presentation preferences may differ; server-wide participation state does not. Preserve local imports, Gateway and OTS data and route geometry. |
| PLI | Always-on daemon receives and retains scoped last-known positions; authorized browser snapshot/stream independent of login lifecycle; see Section 7.5. |
| APIs | Update all active and compatibility wrapper paths consistently, authenticated HTTPS and CSRF/origin protection; Mesh ID explicit on every scoped read/write. Don't leak a token to routine status/browser caches. |
| Upgrade / service restart | Backup database/credential refs; transactional schema migration; no drop/recreate of existing journals; installer preserves config. Recovery instructions for migration failure. |

**API contract (logical, not a claim of existing endpoint names).** Prefer adapting existing route names/version wrappers rather than multiplying endpoints; map these operations onto current authenticated API conventions. Read/list/status responses include `meshId`, display name, lifecycle, local map status, peer counts, pending/error state and last sync, no secret. Mutations explicitly name `meshId`; invalid/missing ID never defaults to first membership. Example routes for design only:

| Logical API | Method / operation |
|---|---|
| List/status | GET collection or scoped membership, peers, journal, heads; paginate bounded history |
| Create / Join | POST JSON name or token; validated, transactional, idempotent; token never in URL |
| Invite | Authorized POST to request deliberate QR/manual export, no-cache; keep text fallback if QR fails |
| Pause / Resume / Leave | POST scoped ID and explicit action; enforce server-wide confirmation and generation/version checks |
| Map visibility | POST scoped ID + local visibility value; do not change network lifecycle |
| Sync | POST scoped ID; enqueue bounded reconcile and return accepted state, not false completed status |
| Publish / Remove / Restore | POST scoped IDs plus explicit native object reference or verified payload and operation request ID; confirm destructive scope |
| Migration | POST explicit reviewed plan and confirmation; read-only preview before destructive changes |

Use existing authentication error conventions; return clear validation, forbidden, not found, conflict, unavailable and storage errors; no secret in error body. Stale generation (pause/leave/edit racing with a request) must reject or commit according to one documented transaction ordering, not resurrect state. Retry-safe request IDs for mutating actions; status after successful local commit. Respect existing Multi-user TAK Map policies for which authenticated users can view objects, send, administer enrollment or reveal join codes. Do not change ordinary user access without explicit product approval. If server-wide access is allowed to all authenticated users, make that shared scope clear; do not imply browser-private memberships.

TAK Map acceptance includes multiple concurrent browser sessions, non-Dashboard authenticated account where currently supported, logout/expired session/origin/CSRF/password-change failures, QR and text fallback, browser closed while sync continues, service restart, server-wide per-Mesh actions, isolation between two Meshes and unrelated server/Gateway objects, and full native route round trip.

### 9.3 XTAK Data Sync (Android plugin)

Historical v3 design baseline: D5-r8-r7, versionCode 47; v4 PLI review reference D5.6, versionCode 54. Inspect actual current package before implementation. Preserve recovered XTAK C1 core (SDK 35, NDK 25.1, isolated Maven repo) and r7 diagnostic host integration; do not touch unfinished XTAK6/API36 development. Core is edited/built on the user's Windows computer only if needed, not bundled in plugin ZIP. Inspect actual plugin baseline before implementation; historical source path `app/src/main/java/com/crosstak/xtak/plugin/datasync/`.

- `TokenMeshSettingsStore.java`, `TokenMeshModels.java`, `TokenMeshKeyStore.java`: membership collection, XTM1 model marker, secure per-Mesh credential lookup, legacy migration archive.
- `TokenMeshManager.java`, `TokenMeshCrypto.java`: per-Mesh dispatch, scheduling, session model check and canonical namespace; preserve exact crypto/framing.
- `TokenMeshJournalStore.java`, `TokenMeshPayloadStore.java`, `TokenMeshConvergenceStore.java`, `TokenMeshMissionCatalog.java`: reuse durable journal and adapters, remove secondary Mission enrollment from normal workflow, audit cursor/compaction and distinct scope.
- `TokenMeshQrController.java`, `DataSyncDropDownReceiver` and `XtakDataSyncPlugin.java`: list independent Mesh memberships, create/join/QR/manual and per-row actions; inventory from membership store rather than separate bindings. Maintain distinct TAK Server destinations, contact connector and actual SEND dispatch; use `MissionSendContact` or supported equivalent. Validate eligibility at registration and send; no accidental publish to server.
- Replace only old plugin-owned contact rows with canonical IDs. Keep existing diagnostics during rollout. Rate-limited counts: active memberships, disabled/legacy/key-unavailable, desired recipients, registered and root-present counts, registration rejection reason, dispatch and durable commit result. No raw keys, invitation payloads, native object content or private location in diagnostic logs.

Implement Section 7.5 in the plugin, with actual host self-location, dedicated PLI projection and no journal contamination.

Acceptance: create/join XTM1 only, without any XMS1 import, and see named Mesh in native Object Details → SEND → Contacts automatically even offline. SEND a point and verify local journal commit before network connection. Sync with TAK Rig and TAK Map using same UUID, then update and remove, verify tombstone/catch-up. Test duplicate names, multiple selected recipients, ordinary contacts, TAK Server Missions, pause/leave and app restart. Actual installed APK/device behavior required. No fake position workaround.

## 10. Legacy migration and compatibility — mandatory safe upgrade

### 10.1 Why migration is explicit

A legacy XTM1 group may hold zero, one or many separate XMS1 Missions, and different peers may have different binding inventories. Local zero bindings does not prove the group is empty everywhere. Reinterpreting all group members as one shared Mission could unintentionally change data audiences, collide with existing IDs or destroy history. New v3 groups have a model marker; unmarked credentials and old state require explicit migration. A same-name match is never sufficient. Do not auto-merge all legacy Missions, derive new group keys from an old shared key, or rewrite `missionId` on historical ops.

### 10.2 Migration workflow

Before any conversion, stop affected legacy background sessions, record explicit source version and per-Mission identity, binding state, head/tombstone counts, pending operations, cursor integrity and credential availability. Back up durable stores and protected credentials using existing secure backup procedures; verify backup and rollback ability. Keep all unrelated memberships and server data intact. Provide a read-only preview showing source group and Mission IDs, affected trust audience, pending/conflict counts, proposed destination Mesh(es), objects/tombstones, and limitations. Require explicit operator confirmation. If data cannot be reconciled, mark migration incomplete; do not discard it.

| Legacy case | Required action |
|---|---|
| Group with zero local bindings | Offer create a new v3 Mesh, or coordinated promotion of the existing empty group only under conditions below. Do not auto-create a binding because the local count is zero. |
| Group with one existing Mission | Default: create one new v3 Mesh with fresh UUID/key, approved content migration. Retain old group and original journal in archive. |
| Group with multiple Missions | Default: separate new Mesh per chosen legacy Mission, each independently random UUID/key, explicit audience review and invitation distribution. No automatic combined Mesh. |
| Existing v3 membership | In-place upgrade preserves UUID/key/journal, flags, peers, identities; no re-enrollment. |
| Malformed/corrupt/missing credential/history | Quarantine affected scope, preserve recoverable archive, show repair required; don't advertise or advance cursor. |

**Coordinated promotion of an empty v2 group (optional, explicit).** Only when operator confirms that all intended participants agree to the new one-Mesh trust domain and no legacy Mission history/binding with this UUID exists or needs migration on any participant. All participating apps must be upgraded or legacy devices knowingly excluded. Keep group UUID/key only in this reviewed case, mark `meshModel` v3 and initialize empty journal atomically. If any uncertainty or missing participant/history, prefer new UUID/key. Export newly marked XTM1 invite; other devices must explicitly accept the v3 conversion with matching ID/key, not silently treat an unmarked invite as v3. Do not accept a same-UUID key replacement. The currently observed XTAK group with zero local bindings may be a candidate, not proof that promotion is safe.

### 10.3 Migrating content to fresh Mesh namespaces

- Prefer one operator-led conversion from a reconciled, verified legacy snapshot after freezing affected old journals; enumerate head winners, live verified payloads, tombstones, gaps/conflicts and unsynced edits. The conversion coordinator is for one-time migration only, not a master in normal sync.
- Preserve the original legacy journal, operation IDs, origin sequence, metadata, head/tombstone records and payloads unchanged in a protected read-only archive. Do not put old history under a new UUID or claim old high-water in a new Mesh.
- For each approved destination Mesh, create a new v3 membership with fresh UUID/key. Seed authorized live objects as new baseline operations in that namespace (new opId/sequence/rev, `baseline=true, repair=false`, original native UID/geometry/payload and local source provenance). Seed retained tombstone heads as fresh baseline REMOVE operations where representable by the existing serializer and verified payload rules, to preserve intentional absence and guard against stale imports. Never invent missing historical payloads; unresolved tombstone transfer/format is a migration blocker until tested or resolved explicitly. All peers receive the new baseline via ordinary v3 reconciliation, not separate independent imports of the same legacy snapshot.
- Preserve a durable conversion manifest mapping source group/Mission/head/opId to destination Mesh/new opId and outcome, not exposing keys. Re-running the same migration is idempotent by manifest/transaction; never repeatedly create baseline ops. New operations do not pretend to be original legacy edits. Explicit user restore is a fresh non-baseline operation.
- If source history has gaps or pending edits that cannot be reconciled with other legacy peers, retain them in archive and show what is missing. Operator may choose a partial snapshot only after explicit warning and approval; never claim complete migrated history. Do not auto-copy a user's private local/OTS data or an unrelated legacy Mission just because it shares a group key.
- Distribute new invite(s) intentionally to correct recipients. No automatic import of old audience into every new Mesh. Do not revive old traffic on new sessions. Keep old data until operator explicitly approves archive purge; never delete a journal merely because new sync succeeded.

### 10.4 Atomicity, rollback and recovery

Plan schema migration with journal/credential consistency check, durable migration version, staged writes, atomic activation and verified commit. If crash before activation, resume idempotently or roll back to protected backup; no half-created contact or active key without journal. If after activation, resume from durable state/manifest. Do not downgrade new journals into old schemas or restore stale origin counters while v3 traffic may exist. Document rollback as either restore pre-upgrade state with v3 writes archived separately and explicit operator consent, or retain new state and fix forward. Never silently lose post-upgrade writes. Include backup/restore instructions per app and test normal restart, in-place upgrade, failed migration, attempted downgrade and interrupted conversion. Preserve signing keys separately; exclude secrets from source packages.

## 11. Acceptance tests and release gates

All tests are requirements for future execution, **not reported results**. Run source-level and mocked tests first, then actual Android↔Android and Android↔Linux sessions. Use synthetic credentials/data only in fixtures. Report PASS/FAIL/NOT RUN with exact app builds, peer pairs, network conditions and evidence. A successful build or visible SEND row alone is not a synchronization pass.

### 11.1 Required topology / interoperability matrix

| Pair | Direction / roles | Mandatory cases |
|---|---|---|
| TAK Rig ↔ TAK Map | Both create/join directions; both TCP client/server roles | XTM1 QR/manual, offline send, full round trip, reconnect, two simultaneous Meshes |
| XTAK Data Sync ↔ TAK Map | Both directions/roles | Native SEND, full journal/payload exchange, tombstones, server coexistence |
| XTAK Data Sync ↔ TAK Rig | Both directions/roles | QR/manual, offline and online send, native object fidelity, conflict convergence |
| All three | Same Mesh plus second distinct Mesh | A/B membership overlap, isolation, fanout, fair sync, restart, no duplicate projection |
| Each v3 ↔ legacy baseline | Where wire parser permits | Old model rejected before v3 data, no fallback, no false synced status |

Suggested topology: Mesh A joined by all three; Mesh B by Rig and Map only; Mesh C by XTAK and Map only. Include duplicate display names and same native UID in different scopes. Verify Rig cannot access C and XTAK cannot access B; Map sees independent journals. Switch pause/leave on one Mesh while another is transferring. No cross-scope data, credential, peer list, queue or checkpoint leakage.

### 11.2 Functional, data and fault acceptance checklist

| ID | Test | Pass criteria |
|---|---|---|
| E01 | Create while offline | One XTM1, stable UUID=Mission ID, fresh key, durable membership and immediately eligible SEND destination; no XMS1 prompt |
| E02 | Join second/third Mesh | Existing membership persists; simultaneous distinct keys/states; no overwrite |
| E03 | Duplicate import / name | Same ID/key idempotent; same name/different ID distinct; same ID/different key rejects without mutation |
| E04 | QR, image, paste, export | Equal exact token decode and canonical fields across apps; no external service, secret logging or cache |
| E05 | Invalid invitation | Bad prefix, Base64, duplicate JSON key, UUID/model/key/type/oversize/ambiguous QR rejected, prior state untouched |
| E06 | Lifecycle | Pause, resume, map hide, leave/rejoin/rotation as defined; scoped cancellation; old invite cannot join newly rotated UUID/key |
| S01 | Native XTAK SEND | Object Details → SEND → Contacts shows joined Mesh without opening Data Sync, no peer or server, SHOW ALL both states; actual commit tested |
| S02 | Multi-destination | Explicit A+B publish creates independent ops, no OTS echo, partial failure accurately reported; retry idempotent |
| S03 | Invalid write | Left/paused/key-unavailable/unsupported kind/stale generation rejected without false saved state |
| S04 | Object scopes | Same native UID in A/B/local/server; edit/delete/hide one scope leaves others unchanged; no fake markers or UID rewrite |
| N01 | Wire vectors | XMS2/XTP3 exact Java/Kotlin/Python known-answer fixtures, both roles; wrong key/UID, corrupted tag, nonce/counter replay, truncated frames rejected |
| N02 | Multi-group sockets | Shared port dispatch correct, busy fallback 42421–42452 actual port, bounded concurrency/peer list, fair retry |
| N03 | Networks | Wi-Fi/Ethernet, blocked broadcast, reachable LAN/VPN/ZeroTier bounded unicast, network change, offline/reconnect, sleep/wake, server/browser close |
| N04 | Model negotiation | Matching UUID/model accepted; missing marker/incorrect ID/legacy rejection before data; no unknown frames |
| J01 | Simple/bidirectional lag | A knows {A:381,B:42}, B knows {A:376,B:45}; both converge to {A:381,B:45} and same heads, exact immutable IDs |
| J02 | Gap | A:1,2,4 => highWater 2; verified 3 => 4; safe checkpoint only with verified state |
| J03 | Concurrent heads | baseline priority, rev, UTF-16 lexical origin then opId; nonwinning history preserved; all three same winner |
| J04 | Identity fork | Same opId different bytes or same Mesh/origin/seq different opId quarantined; no head overwrite/cursor advance |
| J05 | Offline delete/restore | Tombstone survives restart/compaction; old peer cannot resurrect; explicit fresh restore only |
| J06 | Duplicates/reordering | One append/projection update for identical op; no repeated ADD on reconnect, no echo to other Mesh/server |
| J07 | Compaction | 5,001+ mixed-origin ops, gaps and old peer; safe verified prefix only, retained heads/tombstones/hash payloads; reject incomplete checkpoint |
| J08 | Failure/crash | Disk full, invalid hash/size/chunk, malformed XML, partial commit, timeout, power loss before ACK; no false ack or sequence/nonce reuse |
| J09 | Cross-scope injection | Valid A key tries B Mission ID/head/op; reject, no write/ack/cursor advancement in either B or wrong scope |
| O01 | Point fidelity | CoT UID, type, SIDC/usericon, metadata, coordinates and altitude round trip |
| O02 | Route fidelity | Two editable control waypoints and 253+ snapped road vertices remain intact through sync, save, reopen, export |
| O03 | AREA fidelity | Circle/ellipse/rectangle/polygon, rotation, styles/alpha, native payload, update/delete preserved |
| O04 | FILE | Verified bounded bytes, hash/path restrictions, unsupported send clearly disabled; no execution |
| O05 | Optional features | Capability-gated direct share/chat scoped to membership, no unsolicited extension frames or server leakage |
| P01–P15 | Normative v4 PLI | All Section 7.5.8 tests pass; retained last-known fixes, consent, ordering and always-on server behavior |
| M01 | Legacy zero binding | Unmarked token identified; explicit promotion only after required review; new v3 contact after confirmed enrollment |
| M02 | Legacy one/multiple | Separate fresh Mesh keys/IDs, legacy history unchanged, approved seed/tombstone and manifest verified; no silent audience merge |
| M03 | Migration failure/rollback | Interrupted conversion idempotent, backup restored safely, new writes not silently lost, credential/journal consistency |
| U01 | TAK Map access | Existing authorized authenticated users work; unauthorized/CSRF/origin/expired/password-change controls intact on every wrapper |
| U02 | TAK Map persistence | Browser closed, service restart, multiple browsers; server-wide state consistent; per-Mesh actions don't affect unrelated memberships |
| U03 | Android persistence | Plugin/TAK Rig upgrade/restart, protected keys, no clear data, independent memberships and pending work survive |
| R01 | Regression | TAK Server Mission functionality, Gateway, Voice Mesh, map/navigation/offline data, ordinary contacts/settings/signing unaffected |

### 11.3 Completion criteria

Core v3: single invitation, multiple isolated memberships, secure scoped transport/model agreement, verified receive/journal/checkpoint/tombstone, lifecycle and no bridge. Full v3: additionally durable bidirectional publication/edits/delete, UI and SEND support, native POINT/ROUTE/AREA fidelity, migration/recovery and actual cross-app acceptance matrix. Full v4 additionally requires all applicable Section 7.5 PLI obligations and P01–P15, including receive-only headless support. V3-only peers remain object-compatible but are not Full v4. Full v5 additionally requires Section 7.6 and C01–C22, with the applicable native API contract. Legacy optional chat is not v5 chat; optional direct-share remains separate. Partial implementations must state what is not supported. A successful QR import, group authentication or local contact row is not Full conformance. Stop release on any unauthorized cross-scope transfer, corruption, false acknowledgment, migration data loss, invalid native object geometry, or crash regression.

### 11.4 V6 acceptance and cross-app release gates [NORMATIVE]

In addition to every applicable inherited acceptance gate, test each upgraded transport independently and across actual current TAK Map, TAK Rig, XTAK Data Sync and VEIL peers. Use shared fixtures for exact UTF-8 size, page assembly, capability fallback and payload boundaries. Report role-specific limits explicitly; a publisher-only VEIL build is not a full bidirectional FILE receiver or Full v6 certification.

| ID | Test | Required result |
|---|---|---|
| V601 | Legacy and upgraded negotiation, one capability only, no hint, malformed offer/echo | No unnegotiated extension, unchanged XTM1/model/key and independent Chat/PLI |
| V602 | Empty, one-page, 670, 5,000 and 10,000-head inventories | All heads and highWater entries assembled exactly, no fixed single-frame head limit; each frame bounded |
| V603 | UTF-8 multibyte metadata, page boundaries, large single entry | Measure actual serialized bytes including envelope; never exceed 98304; explicit oversize error |
| V604 | Missing/duplicate/out-of-order page, changed snapshot ID, repeated keys/heads, malformed JSON, foreign Mission, premature final/EOF | Abort incomplete or inconsistent exchange; no checkpoint/false success |
| V605 | Concurrent edit/delete/compaction during pagination, reconnect after interruption | Consistent snapshot, retained payloads/tombstones, eventual convergence without new ADDs |
| V606 | Many origins, CHECKPOINT over frame limit, quota and disk exhaustion | Fail explicitly before unsafe transfer/adoption; preserve verified state |
| V607 | Raw payload sizes 0, 1, 49151, 49152, 49153, 33554432, 33554433, 128 MiB, 256 MiB, 536870912, 536870913 | Correct negotiated inclusive limits, 512 MiB content exactly verified and +1 rejected; legacy cap preserved |
| V608 | Invalid chunk index, empty chunk, oversized cumulative data, hash/size mismatch, disk full, interrupted stream, restart | No unverified commit, checkpoint or ACK; bounded staging and memory; retry stable identity |
| V609 | Slow progressing link, stall, concurrent Meshes, pause/leave, worker exhaustion | No legacy premature timeout, bounded resources, cancellation and fair scheduling |
| V610 | In-place v5 upgrade and explicit rollback constraints; mixed v5/v6 and oversized legacy inventory/file | Existing credentials, journals, visibility and settings preserved; compatibility failure is visible, no false sync |
| V611 | PLI, Chat, native SEND, map, TAK Server, Voice Mesh and unrelated functionality | All applicable inherited regressions pass; unchanged schemas and behavior |
| V612 | VEIL publisher-only policy | No inbound PLI/Chat/object commit or relay; no false durable acknowledgment or convergence; verify actual allowed weather transfer behavior with legacy and upgraded peers |

Record exact source hashes, package hashes, test commands/results, peak RAM and temporary/durable disk usage for large payloads, actual traffic and slow-link behavior. Cross-app release requires real bidirectional exchange in each supported pairing/role and physical resource-constrained device validation, not only mocks. A role-limited build must disclose untested or unsupported functionality.

## 12. Build sequencing, verification and handoff

1. **Contract freeze and source audit:** identify exact current ZIPs/source checksums and active code paths in each app, distinguish present vs missing requirements. Confirm envelope/optional model field parsing and MISSION_OPEN/ACCEPT handling, migration source data and actual host SEND action. Build non-secret vectors from real serializers; no application package yet.
2. **Shared core:** membership collection, secure credential store, scoped journal engine, model-aware handshake and migration preview. Implement reusable test fixtures across Java/Kotlin/Python. Retain existing wire constants and verify inherited journal invariants. No auto data conversion.
3. **TAK Rig and TAK Map integration:** implement membership UI and explicit publication, server-side network worker/API scope, projections and lifecycle. Coordinate actual device/server interop, with test Meshes and synthetic data before upgrading operational memberships.
4. **XTAK Data Sync integration:** implement v3 membership-driven SEND and scoped commit, retaining working C1 core. Validate actual native SEND and cross-app sync; remove temporary core diagnostics only when confirmed and explicitly requested.
5. **Migration and release:** test protected backup, explicit migration, rollback and compatibility. Run complete acceptance matrix and regression suite. Package each app only after separate explicit authorization, versioned source-only ZIP with exact validated baseline, correct version/build metadata, no APK/build caches/keystores/credentials/private datasets, CRC, fresh extraction, SHA-256 and truthful validation report. Follow user's usual per-app handoff command conventions. For XTAK core, local Windows workflow only; preserve XTAK6 separately.

Implement v4 PLI after auditing inherited v3 functionality and the exact current PLI serializers, source APIs and UI in each application. Run Section 7.5.8 before claiming Full v4. Implementation order may change by availability, but do not ship a partial change as interoperable v4 or enable it on existing real Meshes without migration readiness. Do not combine unrelated upgrades, API modernization, UI redesigns or network features with this architecture change.

### 12.1 Handoff checklist for a future build conversation

- Exact target baseline/version/hash and peer baseline(s).
- Current code-path inventory and compliance matrix against numbered requirements/tests above.
- Planned schema and key migration, backup and rollback behavior; no silent legacy reinterpretation.
- Source changes limited to requested scope, with staged patch/validation before explicitly authorized package.
- Actual test results (mock/static vs device/server) and outstanding conditions. Preserve old versions as rollback reference.

Suggested request to accompany this file: “Implement the attached TMS-FINAL 5.0 specification for this application's current source baseline. First audit the exact source and peer compatibility, then stage only the required changes, preserving all existing data and unrelated functionality. Do not package until I explicitly request a build.”

## Appendix A — Non-secret fixtures and expected invariants

These are deterministic test-only credentials. **Never deploy or distribute them as real invitations.** Use fixed test keys only in isolated unit/interop test environments. The v3 model marker is normative; new envelope fixture below is computed from compact UTF-8 JSON.

```json
{"v":1,"groupId":"11111111-2222-4333-8444-555555555555","name":"TEST ONLY - Mesh A","key":"AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=","meshModel":"ONE_MESH_ONE_MISSION_V3"}
```

```text
XTM1:eyJ2IjoxLCJncm91cElkIjoiMTExMTExMTEtMjIyMi00MzMzLTg0NDQtNTU1NTU1NTU1NTU1IiwibmFtZSI6IlRFU1QgT05MWSAtIE1lc2ggQSIsImtleSI6IkFBRUNBd1FGQmdjSUNRb0xEQTBPRHhBUkVoTVVGUllYR0JrYUd4d2RIaDg9IiwibWVzaE1vZGVsIjoiT05FX01FU0hfT05FX01JU1NJT05fVjMifQ
```

Expected decoded Mesh UUID = Mission UUID = `11111111-2222-4333-8444-555555555555`; decoded key = bytes `00 01 ... 1f`; model exactly `ONE_MESH_ONE_MISSION_V3`. The old v2 fixture without `meshModel` must be identified as legacy, never silently enrolled as v3. A second distinct UUID/key must have a separate store, listener context and SEND ID.

Authenticated v3 mission negotiation fixture (JSON field order not significant):

```json
{"type":"MISSION_OPEN","missionId":"11111111-2222-4333-8444-555555555555","meshModel":"ONE_MESH_ONE_MISSION_V3"}
```

```json
{"type":"MISSION_ACCEPT","missionId":"11111111-2222-4333-8444-555555555555","meshModel":"ONE_MESH_ONE_MISSION_V3"}
```

Reject another missionId or missing model; no SUMMARY after rejected negotiation. Derive binary crypto vectors from actual peer implementations with fixed test-only nonces/keys, not from approximate prose. No captured crypto vector is claimed here.

```text
Mesh A / origin a received 1,2,4 -> contiguous highWater=2
Mesh A / origin a receives 3 -> highWater=4
Mesh B / origin a received 1 -> highWater=1, unaffected by Mesh A
Same opId and same verified content repeated -> no new append
Same Mesh/origin/seq with different opId -> quarantine, no cursor advance
Ordinary baseline cannot outrank a non-baseline user edit
Equal revision and origin -> greatest opId by UTF-16 lexical order
Paused A, enabled B -> A no publication/session; B unaffected
```

UTF-16 test: compare origin `U+10000` (surrogate pair D800 DC00) with `U+E000`; Java/Kotlin order places U+10000 before U+E000, even though Unicode scalar order is opposite. Python must use matching code-unit comparison, not default code-point ordering. Lexical opId `op-9` sorts after `op-10`; identity fork checks take precedence over tie-break.

## Appendix B — Change control

This v6.0 document supersedes v5.0, v4.0 PLI20, v3.0 and v2.0. Sections 4.6.1–4.6.2 and 11.4 govern the two v6 changes; all other inherited rules remain in force. The following historical v5 change-control statements apply to retained features. Section 7.6 and Appendix C govern all new chat functionality; legacy optional-chat references are historical only. No change to inherited Section 7.5. It preserves the v3 object architecture, model marker and wire protocol, and replaces the earlier optional PLI guidance with normative Section 7.5. The predecessor is historical evidence, not a parallel normative instruction to require XMS1. Retained v2.0 wire, journal and fidelity guarantees are reproduced in this file so it can be uploaded alone for future TAK Rig/TAK Map/XTAK work. Any future change to model marker, identity, keying, authorization, frame order, checkpoint semantics or migration requires explicit coordinated review, new specification revision and compatible cross-app test plan. No changes to independent TAK Server Mission sync or Voice Mesh are implied.

**Final rule: One TOKEN MESH is one serverless Mission. Join another TOKEN MESH to join another Mission. One invitation, one identity, one independent trust domain, one scoped journal, one SEND destination.**

---
## Appendix C — XTAK Mesh Chat host and inter-plugin API 1.0

# XTAK Mesh Chat — Host and inter-plugin API contract 1.0

**Companion to TMS-FINAL 5.0 / Chat Profile 1** | Design target, not an implemented API | 2026-11-25 (US Pacific)

## A1. Scope, source evidence and decision

Data Sync (`com.crosstak.xtak.plugin.datasync`) owns the single XMS2/XTP3 engine, memberships, credentials, scoped chat record admission/relay and transport leases. Mesh Chat (`com.crosstak.xtak.plugin.meshchat`) owns local endpoint keys, plaintext history/outbox, native chat presentation, trust decisions and recipient receipts. XTAK core owns native dispatch and a narrow, host-loaded broker contract. No separate enrollment, duplicated discovery socket, direct access to another plugin's private storage, raw key export, or independent chat composer. The existing permanent signing identity is retained. Initial Mesh Chat version 0.1.0 / vc1 is proposed; no build is authorized by this contract.

Source evidence: the user-uploaded `XTAK-Chat-Source-Audit-20261125-171211-448.zip` (SHA-256 `99f6a1046699eaa5ecbace7272a5866916b5c6677422b7aa1eef33490afd7e82`) contains `ATAK/app/src/main/java/com/atakmap/android/chat/ChatManagerMapComponent.java`, `GeoChatService.java`, `ChatDatabase.java`, `contact/PluginConnector.java`, `ipc/AtakBroadcast.java` and plugin map components. In the main send path (ChatManagerMapComponent approx. 775–850), native history is persisted first and a `PluginConnector` on an IndividualContact results in a broadcast intent containing the message Bundle instead of normal dispatch. All Chat Rooms emits an additional plugin broadcast, then follows ordinary routing. The alternate `sendMessage(Bundle,String[])` path (approx. 1157–1183) calls GeoChatService directly. GeoChatService send overloads (approx. 654–730) dispatch externally and `sendStatusMessage` (approx. 322–380) dispatches receipts directly; `sendReadStatus` excludes groups. `onCotEvent` includes native database/UI and receipt processing, and `persistMessage` alone is not equivalent to full receive/notification routing. Consequently PluginConnector alone is insufficient to guarantee confidentiality or correct receipts. Audit exact current C1 tree including all transitive callers, group expansion, plugin loader/registry and ChatLine serialization before patch. Collected source does not establish a secure existing cross-plugin broker or a complete host loader identity API.

**Decision:** plan a narrowly scoped host core extension if a source-verified equivalent does not exist. Do not ship a plugin-only workaround that uses globally visible intents or falls back to conventional CoT. Do not require a core rebuild merely to build either plugin: export the patched host API JAR once, use it as `compileOnly` in both standalone sources, never bundle host classes in APKs. Actual patched host build/signing and API JAR provenance must be verified. Existing unpatched host may retain all legacy functionality but Mesh Chat must report incompatible host and remain disabled. No changes to source are made by this document.

## A2. Host broker and trust boundary

Proposed host namespace `com.atakmap.android.chat.meshbridge`, exported from the same parent-loaded host API JAR to both plugin classloaders. Use Java interfaces and bounded `android.os.Bundle` values containing only documented primitives, strings, byte arrays and lists of primitive Bundles; defensive copies at boundary, no plugin-defined Parcelable/Serializable/Class or arbitrary Intent actions. The broker is an in-process singleton in the host classloader; never instantiate duplicate copies in plugins. No exported Android component or public broadcast is required. If source proves plugins are isolated processes, stop and design a signed explicit Binder equivalent rather than assume same-process access.

Host plugin loader creates opaque, revocable capabilities bound to actual validated plugin descriptor, expected package ID, installed signing certificate and loaded instance; broker checks those capabilities on every register, call and callback. Use existing host-approved signer policy plus exact expected package ID; signing certificate alone is not enough because other plugins share it. Do not trust caller-supplied package name, `Binder.getCallingUid()` in same process, `Context.getPackageName()` alone, reflection or arbitrary code on the classpath. Host loader supplies capability directly to plugin instance via audited registration path, not through implicit intent. Host revokes capability and closes handles when unloaded/disabled. This boundary protects cooperative plugins and accidental/ordinary external callers; hostile code executing inside the trusted host process is not a cryptographic sandbox. No claim of isolation from compromised host. If this loader hook cannot be implemented safely, do not enable Mesh Chat; alternate architecture requires review.

### A2.1 Proposed Java signatures (normative semantics, source names frozen for API 1)

```java
// All types below are defined by the host API, not bundled by plugins.
interface MeshChatBrokerV1 {
    int major(); // 1
    int minor(); // 0
    Registration registerTransport(PluginCapability cap, TransportV1 service);
    Registration registerChat(PluginCapability cap, ChatCallbacksV1 service);
    ChatHandleV1 connect(PluginCapability chatCap, int requiredMajor, int minMinor);
}
interface Registration extends AutoCloseable { void close(); }
interface ChatHandleV1 extends AutoCloseable {
    Bundle request(Bundle request); // bounded local request, no network waiting
    void close();
}
interface TransportV1 { Bundle request(Bundle validatedRequest); }
interface ChatCallbacksV1 { void onEvent(Bundle event); }
```

`PluginCapability`, `Registration`, handle construction and broker lookup are host-defined; public construction of capabilities forbidden. Exactly one live transport registration and one chat registration for expected plugin IDs; duplicate register rejected unless previous instance revoked. Handle bound to both registration generations; replacing/unloading either invalidates old handles. `connect` fails clearly if absent/incompatible; major exact, minor ≥ requested and additions backward compatible. No optional method called without capability flag. No direct access from unrelated plugins. Do not make an implementation class in either plugin a cross-loader type.

Calls must not block Android main thread on I/O or network: invoke `request` on bounded serial worker, return only after relevant local durable commit or typed failure; host UI submits asynchronously. Broker validates size/schema before dispatch, no callbacks under transport/storage locks. Events dispatched on bounded serial worker, order monotonic by event sequence within provider generation, UI changes posted on main thread. Use snapshot/cursor rescan for missed/overflow events; callbacks are wake hints, never durability authority. Shut down listeners, registrations and executors on unload. No thread, receiver or stale callback may outlive its generation.

## A3. Request/response schema and ownership

Request envelope Bundle: `apiMajor:int=1`, `apiMinor:int=0`, `requestId:String` UUID (stable across retry), `op:String`, `meshId:String` canonical UUID when applicable, `generation:long` current membership generation when applicable, `args:Bundle`. Response: same `requestId`, `ok:boolean`, `code:String`, `result:Bundle` (or absent), `providerGeneration:long`. Errors: `INVALID`, `UNAUTHORIZED`, `UNAVAILABLE`, `INCOMPATIBLE`, `STALE_GENERATION`, `PAUSED`, `LEFT`, `QUOTA`, `INTEGRITY`, `NOT_FOUND`, `RETRYABLE_IO`, `INTERNAL`. No raw exception or credential in responses. Only `OK` when local operation completed as defined; not remote delivery. Max aggregate request/response 128 KiB, record envelope 16 KiB; list pages ≤64 entries and encoded size cap. Request IDs idempotent for mutations: persist mapping to normalized request hash and result; same ID/different args rejected, retries after ambiguous failure consult authoritative record id. Never reuse request IDs for changed scope. Read calls need no persisted idempotency record. Mutation idempotency survives process restart for queued record IDs; no duplicate admissions.

| op | Arguments | Result / semantics |
|---|---|---|
| `CAPABILITIES` | none | major/minor, profile=1, providerGeneration, enabled, feature flags; no credentials |
| `LIST_MEMBERSHIPS` | `cursor` opaque, `limit` | pages of meshId, name, generation, active/paused/left, chatEnabled; no group secret |
| `LIST_PEERS` | mesh + generation, cursor, limit | transport UID, callsign, team, reachability, chat profile hint; not key trust or delivery proof |
| `LIST_RECORDS` | mesh + generation, cursor, limit | verified canonical envelopes for scoped durable chat inbox/relay; stable record IDs, page continuation, rescan on invalidation; no plaintext DM |
| `GET_RECORD` | mesh + generation, `recordId` | exact canonical envelope if authorized and retained |
| `ADMIT_LOCAL_RECORD` | mesh + generation, `record` byte[] canonical envelope | verifies signature/scope, local ownership (endpoint binding below), membership, seq collision, quota; atomically commit record/outbox; returns recordId, duplicate flag, pending; no automatic native injection or network wait |
| `BIND_LOCAL_ENDPOINT` | mesh + generation, `keyRecord` byte[] | verify self-signed announcement, matching local origin, register endpoint to authenticated Mesh Chat instance and scope, durable; must precede message admission; no private key required |
| `GET_RELAY_STATE` | mesh + generation, `recordId` | durable stored/duplicate ACK facts with bounded counts/last result; not recipient delivery |
| `WAKE_SYNC` | mesh + generation | coalesced scheduler wake, existing backoff/lease; not transmission proof |
| `SET_CHAT_ACTIVE` | mesh + generation, `enabled:boolean` | persists local chat participation policy, cancels active chat phases on disable; leaves object/PLI membership unchanged |

The transport registry admits remote key/msg/receipt records per profile 1; it MUST NOT accept arbitrary raw network frames, CoT, credentials, direct socket endpoints or caller-specified network routing. Local endpoint binding validates origin against host transport identity and only allows local endpoint's signed records through local admission. Relayed records admitted only by authenticated session engine. Mesh Chat owns trust, decrypts private ciphertext locally after verification, stores plaintext and signs receipt records; group text is available to authorized local Mesh Chat and relay store. Data Sync does not need private endpoint keys. Read/clear native history is a Mesh Chat/host concern, not a transport API. Data Sync retains signed records according to spec; no API that deletes remote history.

## A4. Events and crash recovery

Event Bundle: `apiMajor`, `providerGeneration`, `eventSeq:long`, `type`, optional `meshId`, `generation`, `recordId`, `reasonCode`. Types: `TRANSPORT_AVAILABLE`, `TRANSPORT_LOST`, `MEMBERSHIP_CHANGED`, `PEERS_CHANGED`, `RECORDS_CHANGED`, `RELAY_STATE_CHANGED`, `RESCAN_REQUIRED`. No full message plaintext or credentials in callback. On connect, resume or event gap, fetch capabilities + memberships, validate generation, enumerate record pages and reconcile history by immutable record ID. Callback is not a delivery receipt. Membership generation change invalidates session/handle operations for that scope, including pending asynchronous UI actions; re-authorize before resubmission. Scope-wide generation may increment on pause, resume, leave, rejoin or security policy change; persist it and never accept old work by matching UUID alone. On disconnect, retain Mesh Chat's own durable local outbox; stage a complete signed message and idempotency requestId before native submit success. When transport returns, query or re-admit same bytes/id, then update relay state. Crash between native history update and inbox commit is repaired via idempotent upsert and reconciliation; native/UI delivery queue durable before delivered receipt. If UI projection cannot be guaranteed, leave as received-pending-projection and retry. On host restart re-register in either load order, bind endpoints, rescan, rebuild eligible contacts. No duplicate workers; no auto resends to different destinations.

## A5. Native chat routing contract (host extension)

Add one authoritative route registry in the host, keyed by stable native scoped conversation/contact ID, with explicit `CONVENTIONAL` or `MESH` ownership and immutable meshId/endpoint mapping. Proposed IDs: group `tms5:m:<meshUuid>`; direct local alias `tms5:d:<meshUuid>:<remoteEndpointId>`; full wire conversation ID defined in spec. Reserve `tms5:` namespace permanently even when plugin absent, never fall back to conventional contact search. Map endpoint IDs to native synthetic contacts separately from real EUD UID; don't attach connector to ordinary existing contact. GroupContact may need a synthetic individual route target or explicit host branch before group expansion, because current main path only enumerates IndividualContact recipients. Never expand a Mesh group to ordinary contacts. Preserve same-name destinations independently and label transport source in native UI. All Chat Rooms stays conventional and its plugin notification must not auto-fanout to Mesh. A native multi-select mixing scopes MUST be rejected or explicitly split into independently confirmed sends; initial profile rejects mixed scope to avoid implicit disclosure.

Proposed host-facing API (same broker capability protections): `registerRoute(nativeId, scopedDestination, handler)`, `submitNativeMessage(routeId, requestId, text)`, `projectIncoming(routeId, canonicalMessageId, senderAlias, callsign, createdAtMs, text, deliveryState)`, `updateNativeStatus(canonicalMessageId, status, counts)`, `onNativeRead(canonicalMessageId)`, `unregisterRoute(nativeId)`. Use host-defined bounded DTO Bundles and async completion. Handler receives exact selected scope and text, returns durable local acceptance or typed failure. Canonical message ID maps to a globally unique native ID (`tms5:<recordId>` or verified database-compatible deterministic mapping with collision check). Host intercepts before any normal external dispatch and before claiming send success; durable local outbox admission precedes native success. If native persistence currently precedes send, explicitly represent pending/error and reconcile, do not claim delivery. Native incoming projection must use a local-only path updating database, unread state and notification once, preserving message ID and original timestamp; no general `onCotEvent` call unless receipt/forwarding side effects are suppressed by verified host routing. Neither direct injection nor group display sends CoT. Native mark-read emits callback only for actual authorized local view/read; group support must be added where current native read helper excludes groups. Delivery/read status updates affect native UI without dispatching conventional receipt. Preserve unrelated native messages unchanged.

Audit and patch **all** paths: ChatManagerMapComponent main send, alternate `sendMessage(Bundle,String[])`, group expansion and all-chat broadcast; GeoChatService both `sendMessage` overloads, `sendStatusMessage`, receipt input handling, and native notification/persistence/read paths; any external dispatcher bypass discovered by call-site audit. Final guard at native external GeoChat dispatch rejects Mesh aliases, records or scope markers, even if a higher hook is missed. Conventional ingress cannot inject/update Mesh-scoped native IDs. Never use `PluginConnector` broadcast as sole security control. Prevent plugin absence, stale contact, missing callback, mixed destination, failed DB or invalid trust from falling back. Status/retry feedback visible to operator; no plaintext logs. Unload removes eligible contacts/route handles, leaves reserved IDs/history, conventional chat unaffected. Native Mesh history is local plaintext accessible to trusted host; review export/history and backup paths so they don't leak Mesh DM via ordinary exports without explicit authorization. Verify Android 10 and current device UI.

## A6. Build sequence and acceptance gates

1. Audit exact C1 loader/registry, classloader and chat database/UI call graph; freeze broker and routing API; if required, make separately authorized small core patch, export authentic patched `main.jar`, verify source and host signature/version. Do not claim an unpatched API already exists.
2. Data Sync next authorized build: transport profile 1, broker provider, record relay/store, membership lifecycle, capability gating, no changes to v4 object/PLI behavior. Test legacy peers and API absence. Mesh Chat must not advertise availability until engine+host compatible.
3. Mesh Chat initial authorized build: approved icon, management pane, endpoint trust/key storage, native route registration, durable outbox/history, signed messages/receipts, no independent sockets; same signing, standalone Gradle source. Native UI remains primary messaging surface.
4. TAK Map and TAK Rig: same normative profile, per-account isolation, floating Chat widget/appropriate mobile UX; conventional GeoChat separately tested. Run cross-language fixture exchange, actual native integration and privacy tests before operational use.

Required API tests: invalid signer/package/capability; duplicate registration; absent and old provider; load order; unload during send and callback; provider restart; generation change; replayed request ID/changed args; quota and disk failure; transport ACK versus delivered; native main/alternate/group/all-chat sends and all receipt paths with packet capture on conventional interface; forged native CoT matching Mesh IDs; host absent/no fallback; native incoming duplicate and restart recovery; separate conventional and Mesh aliases; two simultaneous Meshes; key replacement; concurrent native read/arrival; no plaintext leakage in logs/backups/export. Existing Data Sync object/PLI and normal GeoChat regressions mandatory. No application package or APK is produced by this document. All interfaces above are proposed contracts, not observed host API symbols or tested runtime behavior.

---
End of TMS-FINAL 5.0. Documentation only; no application source changes, package build or live interoperability certification performed.

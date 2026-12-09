# TOKEN MESH v6 — Connection and Session Management Standard

**Document ID:** TMS-V6-CSS 1.0
**Date:** 2026-12-06 (US Pacific)
**Status:** Normative companion specification for implementation; not a software release or certification
**Applies to:** TAK Map, TAK Rig, XTAK Data Sync, XTAK VEIL, Mesh Chat, XTAK Core and future compatible implementations
**Primary specification:** `TOKEN-MESH-CROSS-APP-FINAL-SPEC-v6.0.md`
**Verified primary specification SHA-256:** `9559de1cc9f210d2dc50a2b23432a013eecb68f0ff4937e0664ed1975e8dd4cd`

> **Implementation directive:** Apply this companion alongside the primary v6 specification. All peers remain equal participants: every eligible peer can simultaneously initiate outgoing connections and respond to incoming handshakes. Authentication must not be serialized behind reconciliation or file transfers. Coordinate redundant reconciliation only after authentication. Inspect the exact current source and interoperating peer implementations before editing. Do not build, package, install or deploy unless explicitly authorized. Issuance of this standard is not evidence of implementation or runtime conformance.

## 1. Purpose and scope

The objective is reliable, decentralized, offline-first synchronization across multiple Meshes, devices and XTAK applications, with automatic recovery from transient failures and no unnecessary interference between discovery, authentication, reconciliation, PLI, chat and file transfers.

On December 6, 2026, a TAK Rig vc305 rectangle sent to SPEAR initially did not appear in TAK Map i025. A manual Sync request was followed by multiple Meshes reporting Reconnecting, a `Mesh handshake failed (TimeoutError): timed out` message, and later Offline while TAK Rig was reported online. A subsequent transfer succeeded and the rectangle appeared. The live Android diagnostic recorded incoming sessions for SPEAR and FIS-B Weather as `busy before accept` at 11:28:08. These observations establish successful object synchronization in at least one attempt and competing session activity in the capture; they do **not** establish the exact cause of the original timeout, a deadlock, worker exhaustion or a rectangle serialization defect.

This standard specifies connection lifecycle, concurrency, scheduling, state isolation, cancellation, recovery, observability and validation. It does not redesign the object model or expand the supported authorization policy.

### 1.1 Relationship to the primary specification

The exact primary document identified above was inspected when preparing this companion. Its Sections 4.3–4.7, 6, 7.5, 7.6, 11 and Appendix C remain applicable, except for the narrowly stated clarifications below:

- Section 4.4: peer UID ordering must not be used to prohibit or indefinitely defer connection initiation or authentication by either peer. Replace any such direction gate with the concurrent authentication and post-authentication contention rules in this companion.
- Section 4.5: retain one active reconciliation lease per `(meshId, peerUid)` in a local engine. Clarify that this lease governs the Mission exchange, not TCP connection establishment, XTP3 proof or secure PING/PONG. Preserve `MISSION_OPEN`, `MISSION_ACCEPT`, `MISSION_REJECT` (`busy`) and the existing exchange order.
- Section 4.7 and Section 6: apply this companion's scheduler, timeout, isolation and cancellation requirements. Retain fair bounded scheduling, immediate event-driven wake-ups and periodic reconciliation.
- Sections 7.5 and 7.6: retain the existing PLI and Chat Profile 1 semantics, including the negotiated post-object chat phase. Independent execution means isolation from unrelated blocking work, not unauthorized new chat sockets or changes to frame ordering.
- Section 11: the tests in this companion supplement, not replace, existing v6 acceptance gates.

No new wire version, mandatory message type, invitation format, cryptographic construction, membership model or credential format is introduced. Preserve XTM1, XMS2, XTP3, existing model agreement, v6 SUMMARY pagination, 96 KiB plaintext frame cap, 48 KiB raw chunks and 512 MiB maximum individual raw object payload. Preserve negotiated extensions and existing feature compatibility; do not send unknown frames to unnegotiated peers. A change requiring new wire behavior must be separately specified, reviewed and negotiated before deployment.

**MUST/MUST NOT** are mandatory requirements for conformance to this companion. **SHOULD** indicates a recommended default, with deviations justified and tested. **MAY** denotes an optional implementation choice. Implementation defaults in this document are design targets, not claims about deployed settings.

## 2. Non-negotiable architectural rules

1. No master peer, elected leader, preferred initiating device, permanent client/server assignment or UID-based direction gate.
2. An eligible peer MUST be able to initiate a connection and answer incoming handshakes at the same time, including when both endpoints initiate simultaneously.
3. Discovery, secure authentication, Mission reconciliation and independent FILE retrieval MUST have separate lifecycle state and sufficient independent execution capacity.
4. No reconciliation lease, active file transfer or unrelated Mesh may block otherwise admissible authentication. Membership checks, security validation and bounded admission still apply.
5. Every authenticated connection is independently scoped to exactly one Mesh and remote peer, with its own cryptographic state, deadlines, socket ownership and cancellation context.
6. Duplicate connections MUST NOT cause duplicate committed operations, lost revisions, false acknowledgments, conflicting projections or unbounded retries.
7. Reconciliation MUST remain bidirectional according to the primary protocol and local authorization policy; TCP client/server roles are transport roles only.
8. A transient failure MUST be recoverable without resetting credentials, clearing application data, rejoining a Mesh or restarting a healthy application.
9. Independent Meshes MUST remain operational when another Mesh or peer experiences a failure. A genuine shared listener or network failure may affect multiple Meshes, but must be represented accurately.
10. No artificial file bandwidth cap is required by this companion. Maintain bounded resource use and fairness without unnecessarily slowing legitimate transfers.

## 3. Connection identity, scope and ownership

Maintain logically separate records (physical implementation may differ):

| Scope | Required state |
|---|---|
| Membership | Mesh UUID, enabled/paused state, current credential reference, membership generation and local role/policy |
| Peer | `(meshId, peerUid)`, discovered endpoint and instance, discovery/authentication/reconciliation timestamps, backoff, active and pending work |
| Connection | Unique local connection handle, direction, purpose, socket, stage, deadlines, authenticated Mesh/peer, credential generation, independent crypto state |
| Reconciliation lease | Mesh UUID, peer UID, membership generation, unique owner token, acquisition and progress state |
| FILE job | Mesh UUID, exact object/revision or operation identity, expected digest and size, job state, connection and cancellation owner |

Use the primary specification's verified membership proof and secure PING/PONG before treating a direct connection as authenticated. Discovery alone is not session authentication. A shared Mesh secret authenticates possession of that secret, not an independently hardware-attested peer UID. Never use IP address, display name, callsign or globally selected Mesh as an authorization boundary.

Use a shared listener where appropriate, dispatch using the requested Mesh's credential, and bind the authenticated channel immutably to its Mesh and peer. Multiple Meshes may share a network interface, listener and remote device without sharing credentials, counters, retry state or reconciliation leases.

Each session MUST have fresh protocol nonces and direction-specific keys/counters as specified by v6. Never copy cryptographic state between simultaneous connections. Serialize writes on each channel and maintain its role-specific frame ordering. An outgoing connection and an accepted incoming connection are distinct sockets and must not overwrite or close one another's state.

## 4. Concurrent handshake and reconciliation model

### 4.1 Independent authentication

Both directions follow the existing protocol independently:

```text
Peer A                                            Peer B
  |-- TCP connection A / XTP3 proof ---------------->|
  |<-- TCP connection B / XTP3 proof ----------------|
  |<-> secure PING/PONG on connection A <----------->|
  |<-> secure PING/PONG on connection B <----------->|
  |     A and B are independently authenticated      |
  |     Mission admission / reconciliation follows  |
```

Neither side waits for its own outgoing session to finish before responding to the incoming proof or secure PING/PONG. The order in this diagram is illustrative; both independent exchanges may interleave. A healthy simultaneous handshake test MUST authenticate both connections even if only one is subsequently admitted for reconciliation. A failure or admission limit may still cause an individual connection to fail normally.

Do not hold a reconciliation lease while connecting, waiting for proof, performing secure PING/PONG or waiting in the handshake queue. Do not reject an otherwise eligible incoming handshake merely because a reconciliation lease is occupied. Do not hold a database transaction, scheduler mutex or global engine lock across network I/O.

### 4.2 Post-authentication Mission admission

After authentication, validate the existing `MISSION_OPEN` scope, model, capability negotiation, enabled membership, storage availability and local policy. A successful handshake does not automatically grant permission to exchange Mission data.

Retain the primary specification's one active reconciliation lease per local `(meshId, peerUid)` across the complete object exchange and applicable negotiated chat phase. Independent peers and distinct Meshes MAY reconcile concurrently. FILE_GET uses separate authenticated connection ownership under its negotiated extension and MUST NOT wait for the reconciliation lease.

Lease requirements:

- Acquire atomically at reconciliation admission, after authentication. Tentative admission reservations must be distinguishable from accepted/active exchanges.
- An admitted reconciliation has one owner per endpoint. Do not send object frames until the existing Mission admission contract has succeeded and the local lease is valid.
- On contention, use the existing authenticated Mission rejection reason `busy` where required. Do not add an unsupported admission message or report BUSY as a failed handshake.
- Never cancel an already admitted healthy exchange merely because a redundant connection authenticates. Finish the active work, or cancel only for a genuine failure, deadline, pause/leave or explicit cancellation.
- Release only by matching lease owner token; a late timeout or finally block must not release a replacement lease. Release on completion, rejection, cancellation, timeout and every exception path.

### 4.3 Simultaneous Mission admission and contention recovery

Both peers may request Mission admission after successful authentication. Local admission must be coordinated with the protocol's client/server frame order. A naive blocking lock on each side can cause a circular wait; a naive nonblocking lock with identical retries can cause repeated mutual BUSY.

Implement a bounded, nonblocking admission attempt with prompt rejection/cleanup when admission cannot proceed. On mutual contention, release tentative reservations and schedule independently randomized retry. Both endpoints retain equal initiation rights; jitter is per attempt, not a permanent directional assignment. A useful already active session may satisfy pending requests, subject to the dirty-generation rules in Section 5. Persistent contention MUST be observable and trigger recovery, not endless immediate retries.

An implementation MAY arbitrate between already authenticated, not-yet-admitted duplicate channels using a connection-specific value derived consistently from existing authenticated transcripts. It MUST prove identical decisions at both endpoints, safe reservation cancellation, no preemption of an admitted healthy session, no direction preference based on a stable peer identity and interoperability with existing v6 peers. This is optional; no new wire field is authorized by this document. If common arbitration cannot be verified, use the existing BUSY path with randomized bounded retry.

**Critical distinction:** concurrent authentication is mandatory; redundant simultaneous journal exchanges with the same peer are not. A BUSY result after authentication is acceptable for a redundant Mission request. Both connections succeeding at authentication does not require both to exchange the same journal.

## 5. Synchronization scheduler

All periodic, publication, edit, deletion, chat, resume, discovery and manual synchronization wake-ups MUST pass through a coalescing scheduler rather than independently launching unrestricted connections.

Maintain a per-Mesh dirty generation or equivalent race-safe pending-work indicator. On each durable eligible local mutation increment it and wake the scheduler. Track per-peer work as needed. A session snapshots its relevant generation and reconciliation inventory; a later local change must remain pending even when the current session completes. Clear only the work demonstrably satisfied by the completed exchange; never clear newer work on the basis of an old snapshot or assume all peers are caught up after one peer succeeds. Periodic reconciliation remains the durable fallback for restarts and remote changes.

```text
on authorized durable change(M):
    mark M dirty; wake scheduler(M)

on periodic tick / discovery / Sync enabled / manual wake(M):
    coalesce request; schedule eligible peers fairly

on session admission(M, P):
    snapshot relevant work generation; acquire scoped reconciliation lease
    run existing role-specific exchange

on completion(M, P, owner, generation):
    release only owned lease; record actual completed phases
    if newer work remains or reconciliation incomplete:
        schedule follow-up subject to eligible retry state

on busy / failure(M, P, owner):
    release only owned resources; retain pending work
    schedule appropriate scoped retry
```

- Preserve the primary specification's approximately seven-second active periodic cadence, with jitter and immediate event-driven wake for local changes. Apply existing backoff to failed peers; repeated local events or manual wake-ups must not create a retry storm.
- Keep at most one pending coalesced scheduling item per logical peer/Mesh, or equivalent bounded implementation. Prevent duplicate outgoing work while allowing incoming authentication independently.
- Use fair scheduling across eligible Meshes and peers. An unreachable peer or busy Mesh must not starve healthy peers. One peer's successful exchange does not prove convergence with all others.
- Do not use UI polling, browser refresh, plugin screen visibility or repeated API status reads to create independent reconciliation sessions.
- PLI discovery remains governed by its own normative cadence and age semantics. Chat remains inside the negotiated protocol phase. Do not change these wire profiles to implement scheduling.

## 6. Execution and resource separation

Provide independent capacity for these functions, through separate executors, asynchronous I/O or an equivalent tested architecture:

| Execution class | Responsibilities | Required isolation |
|---|---|---|
| Discovery/listener | Receive advertisements, accept sockets, bounded dispatch | Never blocked waiting for a reconciliation or payload worker |
| Authentication | Incoming and outgoing TCP/proof/PING/PONG | Incoming responder capacity available even with outgoing attempts active |
| Reconciliation | Mission admission, SUMMARY, native operations, checkpoint, DONE/ACK, negotiated chat | No unrelated FILE job may exhaust its execution capacity |
| FILE transfer | Independent negotiated FILE_GET serving/fetching, streaming and verification | No reconciliation lease; dedicated bounded job capacity |
| Persistence/projection | Short durable commits, derived state and UI updates | No network I/O while holding database transactions; avoid heavy work on listener or UI thread |

The exact worker count is platform-dependent. Preserve the primary specification's bounded resource requirements (including its suggested 2–4 concurrent authenticated reconciliation tasks as a starting point), reasonable queue sizes, pre-authentication admission limits and fair retry. Do not spawn unlimited workers, duplicate listeners or per-Mesh scanning loops. Reserve responder capacity explicitly; merely using different queues feeding the same saturated executor is not adequate. If handing an authenticated socket to another worker, transfer ownership atomically and close it if handoff fails.

Keep independent FILE streaming performant. Where the existing negotiated `fileCatalog:1`/FILE_GET profile is implemented (as documented in the i024/vc304 catalog companion), retain metadata-only catalog reconciliation and explicit selected-file downloads. A catalog entry is not a verified payload; do not auto-fetch it or falsely acknowledge verified content. Existing compatibility restrictions for peers lacking the extension remain in force. The v6 primary protocol's in-band payload exchange remains governed by its existing frame order and cannot simply be moved onto a new socket without an agreed extension. Never claim independent legacy in-band file transfer where unsupported.

No throughput guarantee is imposed on arbitrary hardware or network links. Test that ongoing independent FILE transfers do not prevent prompt handshakes or native reconciliation, with no deliberate bandwidth throttling. Preserve streaming and the 512 MiB boundary.

## 7. Durable data, authorization and concurrency

- Enforce membership, scope, generation and local application policy at admission, publication, commit, acknowledgment and late callbacks. A valid handshake cannot override a publisher/receiver-only role or a paused or departed membership.
- Preserve existing read-only Weather Mesh policy for TAK Map and TAK Rig, VEIL publisher-only weather behavior, and TAK Map receive-only PLI. The same connection lifecycle applies without granting new write rights. Do not identify authorization solely by a display name; use the approved application policy and authenticated identity/scope evidence.
- Apply v6 journal invariants transactionally: immutable operation identity, unique origin sequence in scope, byte/hash verification, deterministic winner, tombstones, gap-aware contiguous progress and safe checkpoints. Duplicate identical operations are idempotent; identity forks are not silently accepted. Advance verified cursors/ACK only after the required durable commit. Metadata-only progress is distinct from verified payload completion.
- Keep transaction lifetimes short. Snapshot inventories without holding a write lock over remote round trips. Streaming, verification and expensive native parsing occur outside long-lived database transactions; revalidate state at commit. Use safe atomic or crash-recoverable publication of verified bytes and records.
- Do not replay received projections as fresh local writes. Preserve full geometry, styles, native identities, local suppression rules and shared deletion semantics. Concurrent receive and local edit must follow existing revision conflict rules.
- Preserve existing memberships, keys, journals, pending transfers and maps during upgrade. This companion introduces no migration procedure, re-enrollment requirement, data wipe, legacy conversion or new invitation. Leave unsupported historical data untouched. Do not modify unrelated integrations.

## 8. Deadlines, retries and automatic recovery

Use monotonic clocks for elapsed time and deadlines. Track TCP connect, pre-authentication proof, secure PING/PONG, Mission admission, reconciliation progress and FILE progress separately. Avoid a single fixed deadline inherited from a short handshake for an active large transfer.

The following are recommended starting defaults, not wire requirements or changes to PLI thresholds:

| Operation | Initial default |
|---|---|
| TCP connection establishment | 5 s |
| Complete authentication stage (proof + secure PING/PONG) | 10 s after TCP establishment |
| Mission admission response | 10 s |
| Authenticated BUSY contention | Independently randomized 0.5–1.5 s initially; bounded escalation on repeated contention |
| Transient connection failure | 2 s, 4 s, 8 s, then capped at 15 s nominal, with jitter within cap |
| Active reconciliation/transfer | Progress-aware idle deadline plus bounded overall budget sized for supported slow links |
| New valid peer endpoint or network recovery | Prompt reevaluation and one coalesced eligible attempt |

These values SHOULD be tuned against actual Wi-Fi, Ethernet, VPN/overlay and slower supported links; do not shorten an existing working deadline without regression evidence. Admission deadlines and retry behavior are local policies and must remain interoperable. Do not blindly retry incompatible protocol, wrong key, denied policy or insufficient storage as if they were transient socket failures; record scoped actionable reasons and re-evaluate on appropriate changes or bounded periodic checks. Reset connection backoff on valid authenticated progress and reconciliation backoff on actual successful reconciliation, not merely discovery or repeated BUSY.

Every connection MUST have a cancellation token or equivalent and an owner-aware cleanup path. Watchdogs MUST distinguish meaningful progress (validated protocol stage/bytes, completed verification or commits) from idle keepalives or an endlessly blocked worker. A progressing permitted transfer may exceed a handshake deadline but is still subject to the primary protocol's resource and total budget requirements.

On timeout, close/shutdown the affected socket to interrupt blocking I/O, cancel queued work owned by it, release owned locks and leases, clean incomplete staging safely, retain already committed state and schedule eligible retry. Retry incomplete payloads using the existing exact operation identity and whole-payload retry rules; byte-offset resume is not introduced. If a worker cannot be interrupted immediately, fence it from later commits/status updates and prevent it from occupying the only responder capacity. No global restart is the normal recovery mechanism.

On pause, leave, credential replacement or application shutdown, invalidate the appropriate generation and cancel only relevant work. Pausing one Mesh must not close a shared listener needed by another. On resume/reconnect/restart, rebuild ephemeral state from durable memberships and journals; stale leases and callbacks must not survive as valid work. Handle interface changes, sleep/wake, endpoint changes and peer process restarts without discarding pending operations.

## 9. Connection state and diagnostics

Track discovery, authenticated communication, reconciliation and FILE transfer independently for each `(meshId, peerUid)`. Derive Mesh-level state from its eligible peers, not a process-global status string. A genuine listener/interface outage can affect several Meshes; explain it as a shared cause rather than copying one peer's error onto every Mesh.

| UI state | Meaning |
|---|---|
| Paused | User has disabled synchronization for this Mesh; highest display priority |
| Synchronizing | An admitted reconciliation is actively running |
| Online | Recent successful authenticated communication under the applicable freshness policy |
| Reconnecting | No currently healthy authenticated path is established and retry/recovery is in progress |
| Offline | No reachable authenticated peer within the documented offline window; retry may continue |

A BUSY response is an authenticated contention outcome, not an offline transition. A known active healthy peer keeps its Mesh reachable even if another peer fails. Discovery-only presence is not proof of online authenticated communication. Online is not proof that all content has reconciled. Maintain separate last successful reconciliation, pending work, transfer status and actionable errors. Document actual freshness/offline thresholds, apply them consistently with existing discovery cadence, and do not couple them to PLI stale/invalid/removal thresholds (120/300/1200 seconds).

Log bounded, structured events at useful diagnostic verbosity: connection correlation ID, sanitized Mesh/peer identifier, direction, purpose, stage, elapsed time, outcome/reason, lease admission/release, dirty generation, queue delay, retry delay and final cleanup result. Log connection/authentication errors separately from Mission BUSY, reconciliation and FILE failures. Include aggregate worker/queue counts and active session ages for troubleshooting. Never log group secrets, invitation tokens, session keys, plaintext chat or payloads, or raw authentication proofs. Avoid excessive recurring success logs and persistent private endpoint details; export sanitized diagnostics on user request. Diagnostics must be available without requiring a debug-only or lab-only installation path.

## 10. Cross-application adoption

| Application | Required action |
|---|---|
| TAK Map | Target i026: implement lifecycle and scheduler corrections; audit listener, per-Mesh status and SQLite transaction/connection ownership; preserve server-side operation independent of browser |
| TAK Rig | Target vc306: implement independent responder/outgoing capacity and reconciliation/FILE scheduling; audit Android lifecycle, cancellation and state |
| XTAK VEIL | Review r93 or actual newer baseline for compliance and interoperability; modify only where required, preserving its publisher-only weather and PLI policy |
| XTAK Data Sync | Incorporate companion into upcoming v6 implementation and preserve native host/inter-plugin contract |
| Mesh Chat | Validate provider wake-ups, callbacks, retries and phase ownership; do not create a competing transport or discovery engine |
| XTAK Core | Validate host/provider lifecycle, API and cancellation; avoid duplicate engine ownership; change only as necessary |
| Future clients | Apply companion from initial implementation and document applicable feature/role exclusions |

Applications sharing a host/provider MUST use the existing Appendix C contract rather than independently creating competing Mesh engines for the same identity/membership. A consumer requests synchronization through the provider; a consumer callback is not a transport acknowledgment. No target version above is a claim of completed implementation.

## 11. Mandatory acceptance tests

Use synthetic credentials and objects, exact source baselines, actual peer implementations and deterministic fault injection where possible. Record PASS / FAIL / NOT RUN separately for automated tests and actual device/network tests. Do not equate source inspection, mock tests or successful compilation with field interoperability.

| ID | Scenario | Required result |
|---|---|---|
| CSS01 | Simultaneous outgoing TCP connections in both directions | Both complete independent XTP3 proof and secure PING/PONG; no direction gate or circular wait |
| CSS02 | Incoming handshake while reconciliation active | Authentication completes; Mission admission may return authenticated BUSY; active exchange unaffected |
| CSS03 | Simultaneous Mission admission and repeated collision | At least one useful exchange completes under healthy transport; bounded retries and jitter; no dual-active local lease, deadlock or repeated mutual BUSY loop |
| CSS04 | Both peers publish at the same time | All authorized revisions converge with identical winning heads; no duplicate projection or lost local edits |
| CSS05 | Repeated manual/periodic wake and 10+ publications during active exchange | Coalesced scheduling; newer work causes follow-up; all operations eventually reconcile |
| CSS06 | Three peers, overlapping Mesh memberships, distinct keys and duplicate display names | Independent peer/Mesh status, fair progress, no credential/journal/lease leakage |
| CSS07 | Incoming and outgoing handshake workers under load | Incoming responder capacity remains usable; bounded admission; no unbounded queued sockets |
| CSS08 | Independent 500 MB and 512 MiB FILE transfer while publishing native objects and receiving PLI/chat | File bytes verified, no automatic unrelated payload receipt, normal eligible reconciliation and handshakes continue, no artificial rate cap |
| CSS09 | Stalled TCP, partial proof, delayed PONG or lost Mission admission response | Scoped deadline, socket cleanup and automatic retry; healthy Meshes unaffected |
| CSS10 | Authenticated BUSY while another valid session runs | No false Offline or handshake error; active session preserved; bounded follow-up only if needed |
| CSS11 | Abrupt disconnect during SUMMARY, OP, checkpoint, DONE/ACK or negotiated chat | No false completion; verified durable progress retained; unfinished work recovered per primary protocol |
| CSS12 | Wi-Fi loss/reconnect, changed address/advertised port, sleep/wake and peer process restart | Automatically recover without user re-enrollment or app restart; durable work preserved |
| CSS13 | Pause/resume one Mesh during handshake and transfer while another remains active | Scoped cancellation/generation fencing, correct state, shared listener remains usable |
| CSS14 | Late cleanup races with newly admitted replacement session | Old owner cannot release new lease, overwrite status, resurrect paused membership or commit unauthorized data |
| CSS15 | Parallel commits from distinct peers and local edits, duplicate operations and identity forks | Atomic verified state, existing deterministic conflict rules and checkpoint safety; no duplicate commits or fork acceptance |
| CSS16 | Invalid key/UID, wrong scope, replay, corrupted proof/frame and unsupported capability | Existing security and negotiation requirements unchanged; no unauthorized data/ACK or global retry storm |
| CSS17 | Weather publisher/receiver-only sessions and receive-only PLI | Allowed data continues; forbidden publications/PLI/chat are not enabled by concurrent connections |
| CSS18 | Repeated timeouts, BUSY and cancellations in a soak test | Socket, worker, lease, queue, temporary-file and database connection usage returns to bounded steady state |
| CSS19 | Mixed updated/current v6 peer versions, both TCP roles | Existing authenticated Mission and BUSY frames interoperate; unsupported extensions not sent; limitations reported accurately |
| CSS20 | Provider restart, host/plugin load/unload and duplicate wake callbacks | One provider owner per identity; no competing transport, stale callbacks or false acknowledgments |
| CSS21 | Diagnostics and UI status across injected faults | Stage and outcome attributable to correct peer/Mesh; distinct auth vs BUSY vs reconciliation vs FILE failures; no secret leakage |
| CSS22 | Existing v6 and native application regression suite | Primary v6 gates, object fidelity, file catalog behavior where applicable, PLI/chat, offline state, unrelated application behavior and signing preserved |

Minimum implementation matrix: TAK Map ↔ TAK Rig (both directions and simultaneous initiation), each ↔ VEIL (applicable weather role), XTAK Data Sync ↔ TAK Map/TAK Rig as v6 adoption progresses, then three-way overlapping Meshes and applicable Mesh Chat/Core provider tests. Include an updated/previous-peer interoperability case for each changed transport implementation. Use ordinary networks and representative slower supported links; benchmark actual handshake and native synchronization latency while FILE traffic is active. Report actual throughput rather than assuming a link speed. Capture scoped logs, operation/head digests, timing, queue depths and resource counts without exposing credentials.

### 11.1 Release and handoff gates

Before claiming companion compliance:

1. Inspect exact current source and peer implementations. Produce a difference matrix covering listener dispatch, authentication, admission locks, executors, storage, scheduler, cancellation, status and wire compatibility.
2. Implement and run applicable automated acceptance tests, including simultaneous handshake and contention tests, injected failure/recovery and regression tests. Document any deferred test or actual failure; fix blocking issues rather than conceal them.
3. Preserve existing supported membership/journal/data and packaging conventions. Build only with explicit authorization. Deliver versioned clean source packages, checksums, sizes, changes and validation evidence under the established handoff requirements.
4. Record device/network acceptance separately. User field testing may remain outstanding at source delivery; it is not grounds to defer necessary implementation or falsely claim Full v6/companion conformance.
5. Block a conformance claim on unresolved data corruption, false durable acknowledgment, unauthorized access/publication, nonrecovering handshake deadlock, cross-Mesh failure propagation, persistent contention or secret leakage.

## 12. Change control and interpretation

This companion formalizes the agreed peer-equality architecture. Specific retry defaults, the optional transient-channel arbitration method, implementation-neutral owner tokens and the detailed test suite are engineering decisions proposed by this document. They are not observations about installed code. The original timeout root cause remains open until reproduced or established by source/runtime evidence.

If implementation reveals a true protocol incompatibility, stop and document the exact conflict, propose a negotiated solution, and retain compatibility until separately authorized. Do not silently introduce a leader, UID direction gate, new wire version, invitation format, membership reset or incompatible session behavior.

**Final invariant:** Every eligible peer can initiate and respond concurrently. Authentication is independent of journal reconciliation; redundant reconciliation is coordinated only after authentication; independent negotiated FILE transfers do not block normal Mesh communication; errors recover automatically within their actual scope without compromising durable state or security.

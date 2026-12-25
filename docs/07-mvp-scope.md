# 07 - MVP scope

Status: draft. ADR-0029 requires a remote storage provider and barter participation for phone-only durable setups, without requiring a complete copy on the phone. ADR-0030 defines the single direct-peer subscription service model.

## MVP (v1): private multi-device sync + selective sync + snapshot sharing

*   Apps: iOS, Android, Windows, macOS, Linux.
*   One vault (later: multiple folders), synced across the user's own devices. A phone can sync with other user-owned devices. A durable phone-only setup requires a remote provider and barter participation under ADR-0029 and is a later-phase capability.
*   Client-side encryption of everything, chunk-based store, manifests, version history.
*   Fixed-size chunk store format from ADR-0015: provisional 4 MiB chunks, versioned blobs, wrapped per-chunk keys, and local-only presence tracking.
*   Chunk encryption: AES-256-GCM with 256-bit keys (ADR-0016); XChaCha20-Poly1305 is dropped for v1.
*   Envelope encryption with per-container keys from day one (ADR-0006): the store format carries wrapped keys even though live sharing is not wired up yet.
*   **Selective sync** (ADR-0012, amended by ADR-0029): online-only placeholders, verified on-demand downloads, available-offline pinning, and recoverability protection without a required phone complete copy.
*   **Conflict resolution** (ADR-0021, superseding ADR-0017): ancestry-based versioned last-writer-wins with deterministic tie-breaking and preserved conflict copies.
*   Device management: per-device keys, QR enrollment, wrapped root distribution, recovery phrase setup and restore test (ADR-0010).
*   Metered-network policies, basic bandwidth limits.
*   **Optional home node support** (ADR-0029, superseding ADR-0005 through ADR-0028): headless Linux agent installable as a Docker image where supported and as a plain package or binary. When present, it can act as an always-on durability anchor, LAN sync hub, and optional full-copy replica. It is not required for setup or sync. For users with only a phone, remote storage subscription and barter participation are mandatory under ADR-0029. Supported Freebox models use their available container or VM paths; Freebox Pop uses the native package or binary path. NAS, Raspberry Pi, and any always-on Linux device are also supported. Freebox OS native packaging is a fast-follow.
*   **Snapshot sharing** (ADR-0007): encrypted bundle export/import, passphrase-wrapped (or recipient public key when known). Semantics: a copy, no revocation, stated plainly in the UI.

## Fast-follows (designed now, shipped after MVP)

*   Identity share, read-only (ADR-0007, docs/09): wrap folder key to the stable user identity public key, signed invitations, P2P pull, revocation by rotation.
*   Directory-based discovery (ADR-0013): independent directory servers listed on the official website, signed pseudonymous identity records, custom and multiple directories, no project-run directory requirement.
*   Placement and checking policy (ADR-0014): default replication and checking profile, user overrides, node limits, and negotiation without silent downgrade.
*   Remote storage subscription onboarding and phone-only barter participation (ADR-0011, ADR-0029, ADR-0030): the single supported service runs the open-storage peer agent, participates directly in barter, and transfers bulk data directly between storage peers without phone relay. Managed storage plus reciprocal storage sharing are mandatory for phone-only durable setups, with provider list, account linking, scoped service identity, and independent replica placement.

Explicitly NOT in MVP: live app-to-app sharing, read-write shared folders, public links, erasure coding across external peers, reputation, challenge protocol against external peers, native apps embedded in operator box firmware (Livebox, SFR, Bouygues: closed platforms), remote storage subscription onboarding, phone-only barter participation, and provider API, discovery/relay-only, or phone-proxied subscription models. The bookkeeping and placement layers are interfaces with local-only implementations (own devices as peers).

## Why sync-first still holds

*   It is a complete, useful sync product on its own for users with other own devices; selective sync and snapshot sharing add reach without new protocol. Durable phone-only setup follows the later-phase provider and barter requirements in ADR-0029 and ADR-0030.
*   It de-risks the hardest shared infrastructure (chunk store, keys, sync, mobile background execution).
*   Live sharing then reuses the same chunk store, key wrapping, and transport.

## Milestones (rough order)

1.  Docs pass: all docs/00-10 reviewed; numerical durability target and challenge unit decided.
2.  Spikes: mobile background sync feasibility; crypto lib selection including AES-256-GCM; fixed chunk benchmark and manifest overhead; conflict-resolution validation; headless agent footprint on box-class hardware.
3.  Prototype: two desktops syncing an encrypted folder end-to-end.
4.  Alpha: four platforms syncing, recovery and QR enrollment flows tested, selective sync, conflict handling, and bundle export/import working.
5.  Beta: durability drill (destroy a device mid-flight), metered networks, version history UI, optional home node on a real Freebox.

## Definition of done for MVP

*   Success criteria in 00-vision.md met on all five platforms.
*   Optional home node support verified on at least one real French box (Freebox) plus a generic Linux device.
*   Snapshot bundle exchange verified across all five platforms (export on one OS, import on another).
*   Recovery phrase restore and QR device enrollment verified across all five platforms.
*   Online-only placeholder, on-demand download, available-offline pinning, and recoverability protection verified across all five platforms, without requiring a phone complete copy.
*   Concurrent-edit, delete/edit, and clock-skew conflict tests verified across all five platforms.
*   Store format version 1 verified across all five platforms, including AES-256-GCM, wrapped-key rotation, and online-only placeholders.
*   Independent security review of the crypto design (even informal).

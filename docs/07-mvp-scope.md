# 07 - MVP scope

Status: draft

## MVP (v1): private multi-device sync + selective sync + snapshot sharing

- Apps: iOS, Android, Windows, macOS, Linux.
- One vault (later: multiple folders), synced across the user's own devices.
- Client-side encryption of everything, chunk-based store, manifests, version history.
- Fixed-size chunk store format from ADR-0015: provisional 4 MiB chunks, versioned blobs, wrapped per-chunk keys, and local-only presence tracking.
- Default chunk encryption: AES-256-GCM with 256-bit keys (ADR-0016); XChaCha20-Poly1305 remains an alternative suite.
- Envelope encryption with per-container keys from day one (ADR-0006): the store format carries wrapped keys even though live sharing is not wired up yet.
- **Selective sync** (ADR-0012): online-only placeholders, verified on-demand downloads, available-offline pinning, and the complete-copy invariant.
- **Conflict resolution** (ADR-0017): versioned last-writer-wins with hybrid logical timestamps, deterministic tie-breaking, and preserved conflict copies.
- Device management: per-device keys, QR enrollment, wrapped root distribution, recovery phrase setup and restore test (ADR-0010).
- Metered-network policies, basic bandwidth limits.
- **Home node support** (ADR-0005): headless Linux agent installable as a Docker image and as a plain package; acts as always-on durability anchor, LAN sync hub, and preferred primary full copy. Covers French internet boxes via their Docker/VM support (Freebox Delta/Pop/Ultra), NAS, Raspberry Pi, and any always-on Linux device. Freebox OS native packaging is a fast-follow.
- **Snapshot sharing** (ADR-0007): encrypted bundle export/import, passphrase-wrapped (or recipient public key when known). Semantics: a copy, no revocation, stated plainly in the UI.

## Fast-follows (designed now, shipped after MVP)

- Identity share, read-only (ADR-0007, docs/09): wrap folder key to the stable user identity public key, signed invitations, P2P pull, revocation by rotation.
- Directory-based discovery (ADR-0013): independent directory servers listed on the official website, signed pseudonymous identity records, custom and multiple directories, no project-run directory requirement.
- Placement and checking policy (ADR-0014): default replication and checking profile, user overrides, node limits, and negotiation without silent downgrade.

Explicitly NOT in MVP: live app-to-app sharing, read-write shared folders, public links, erasure coding across external peers, reputation, challenge protocol against external peers, native apps embedded in operator box firmware (Livebox, SFR, Bouygues: closed platforms). The bookkeeping and placement layers are interfaces with local-only implementations (own devices as peers).

## Why sync-first still holds

- It is a complete, useful product on its own; selective sync and snapshot sharing add reach without new protocol.
- It de-risks the hardest shared infrastructure (chunk store, keys, sync, mobile background execution).
- Live sharing then reuses the same chunk store, key wrapping, and transport.

## Milestones (rough order)

1. Docs pass: all docs/00-10 reviewed; numerical durability target and challenge unit decided.
2. Spikes: mobile background sync feasibility; crypto lib selection including AES-256-GCM; fixed chunk benchmark and manifest overhead; conflict-resolution validation; headless agent footprint on box-class hardware.
3. Prototype: two desktops syncing an encrypted folder end-to-end.
4. Alpha: four platforms syncing, recovery and QR enrollment flows tested, selective sync, conflict handling, and bundle export/import working.
5. Beta: durability drill (destroy a device mid-flight), metered networks, version history UI, home node on a real Freebox.

## Definition of done for MVP

- Success criteria in 00-vision.md met on all five platforms.
- Home node usable on at least one real French box (Freebox) plus a generic Linux device.
- Snapshot bundle exchange verified across all five platforms (export on one OS, import on another).
- Recovery phrase restore and QR device enrollment verified across all five platforms.
- Online-only placeholder, on-demand download, available-offline pinning, and last-complete-copy protection verified across all five platforms.
- Concurrent-edit, delete/edit, and clock-skew conflict tests verified across all five platforms.
- Store format version 1 verified across all five platforms, including AES-256-GCM, wrapped-key rotation, and online-only placeholders.
- Independent security review of the crypto design (even informal).

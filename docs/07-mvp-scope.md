# 07 - MVP scope

Status: draft

## MVP (v1): private multi-device sync

- Apps: iOS, Android, Windows, macOS, Linux.
- One vault (later: multiple folders), synced across the user's own devices.
- Client-side encryption of everything, chunk-based store, manifests, version history.
- Conflict handling: last-writer-wins with kept conflict copies.
- Device management: add/remove devices, recovery phrase setup and test.
- Metered-network policies, basic bandwidth limits.
- **Home node support** (ADR-0005): headless Linux agent installable as a Docker image and as a plain package; acts as always-on durability anchor and LAN sync hub. Covers French internet boxes via their Docker/VM support (Freebox Delta/Pop/Ultra), NAS, Raspberry Pi, and any always-on Linux device. Freebox OS native packaging is a fast-follow.

Explicitly NOT in MVP: sharing with other users, erasure coding across peers, reputation, challenge protocol against external peers, native apps embedded in operator box firmware (Livebox, SFR, Bouygues: closed platforms). The bookkeeping and placement layers are interfaces with local-only implementations (own devices as peers).

## Why sync-only first

- It is a complete, useful product on its own.
- It de-risks the hardest shared infrastructure (chunk store, keys, sync, mobile background execution).
- The sharing layer then reuses the same chunk store with external peers.

## Milestones (rough order)

1. Docs pass: all docs/00-08 reviewed, ADR-0005..0007 (keys, chunking, conflicts) decided.
2. Spikes: mobile background sync feasibility; crypto lib selection; chunk store benchmark; headless agent footprint on box-class hardware.
3. Prototype: two desktops syncing an encrypted folder end-to-end.
4. Alpha: four platforms syncing, recovery flow tested.
5. Beta: durability drill (destroy a device mid-flight), metered networks, version history UI, home node on a real Freebox.

## Definition of done for MVP

- Success criteria in 00-vision.md met on all five platforms.
- Home node usable on at least one real French box (Freebox) plus a generic Linux device.
- Independent security review of the crypto design (even informal).

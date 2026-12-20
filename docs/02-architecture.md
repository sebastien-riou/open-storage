# 02 - Architecture

Status: draft

## Device classes

| Class | Role | Notes |
|---|---|---|
| Phone (iOS/Android) | Full sync client; thin storage provider at most | OS kills background network tasks; unreliable as a storage node |
| Desktop/laptop (Linux/Windows/macOS) | Full sync client; primary storage provider | Can be assumed online-ish for hours per day |
| Home node (internet box, NAS, Raspberry Pi, mini-PC) | Always-on provider and LAN hub | First-class device class in the MVP; see ADR-0005 |
| NAS/server (future) | Always-on provider, strongest durability contribution | Later phase |

Consequence: a user's own data must be redundant across at least one device class that is online daily. Phones are clients first. A home node is the ideal durability anchor: always on, on mains power, on the home LAN.

## The home node (internet boxes and friends)

Most users in France have an always-on box at home. Capabilities vary widely by model:

- **Freebox (Delta, Pop, Ultra)**: Freebox OS exposes a documented REST API and supports apps, VMs and Docker. Native or container-based integration is realistic.
- **Orange Livebox, SFR Box, Bouygues Bbox**: closed platforms, no app ecosystem. Integration is NOT possible on the box itself.
- **NAS, Raspberry Pi, mini-PC, old PC**: ideal generic hosts for the same software.

Design consequence: we do not build per-operator box apps. We ship one **headless Linux agent** (the home node) with a small footprint (modest RAM/CPU, ARM-friendly), installable as:

1. A Docker image (works on Freebox via its Docker/VM support, on any NAS, any always-on Linux device).
2. A plain package/binary for Linux.

Freebox OS native packaging is a fast-follow after MVP, not a separate codebase.

### Minimum hardware profile

ADR-0020 sets the minimum reference at **Raspberry Pi 3 Model B class**: 1 GB RAM, a quad-core 1.2 GHz 64-bit CPU, microSD or USB storage sized for the required complete copy, and 100 Base Ethernet or an equivalent LAN. The software baseline is 64-bit ARMv8/AArch64 Linux with a native package/binary; Docker support requires separate validation.

The S6 planning budget is 512 MiB of RAM for the agent and its runtime within the device's 1 GB total, with no swap-dependent correctness. This is a provisional design budget, not a measured agent result. Model B+ devices are in the same reference class but do not change the minimum. Actual agent, container, storage, and network behavior remain subject to S6 validation.

Roles the home node plays:

- **Durability anchor**: the always-on replica of the vault; data placed there meets the "one online device" requirement even if all laptops are closed for a week.
- **LAN hub**: when phones and laptops are home, they sync against the box at LAN speed, avoiding mobile data and cloud round-trips.
- **Future storage-sharing provider**: an always-on node is the highest-quality contributor to the barter network (v2).
- **Preferred primary full copy** when selective sync is enabled (ADR-0012).

The home node runs the same chunked store, placement, and transport layers, minus the GUI. It is just a peer with better availability, not a special server: it holds no keys that other devices do not hold, and it must not become a single point of failure for confidentiality.

## Selective sync and chunk presence

The chunk store supports both local chunks and remote chunk references. A manifest entry can therefore represent either materialized content or an online-only placeholder.

- Per-device states are available offline and online-only (ADR-0012).
- Per-device presence is local cache metadata, not part of the signed vault manifest (ADR-0015).
- The complete-copy invariant requires at least one complete copy in the user's own storage, on a device or home node.
- On-demand download fetches missing chunk blobs through the same verified protocol as normal sync.
- Eviction applies only to online-only cached chunks, never to pinned available-offline content, and never to the last complete copy.

## Layered view

```
+--------------------------------------------------+
|  Apps / folders (user surface)                   |
+--------------------------------------------------+
|  Sync engine (change detection, conflicts)       |
+--------------------------------------------------+
|  Chunked encrypted store (content-addressed)     |
+--------------------------------------------------+
|  Placement & repair (replication/EC, peers)      |
+--------------------------------------------------+
|  Transport (NAT traversal, relays, encryption)   |
+--------------------------------------------------+
|  Identity & keys (per device, recovery)          |
+--------------------------------------------------+
```

## Core concepts

- **Chunked store**: files are split into fixed-size 4 MiB plaintext chunks, provisional under ADR-0015. Each chunk has a random content key wrapped under its container key. Chunk blobs carry format and algorithm identifiers, nonce, ciphertext, and AEAD tag.
- **Chunk encryption**: AES-256-GCM with 256-bit keys (ADR-0016); XChaCha20-Poly1305 is dropped for v1.
- **Chunk ID**: SHA-256 of the ciphertext. Container key rotation does not change chunk IDs.
- **Manifest**: an encrypted file listing, mapping a folder view to chunk references and wrapped content keys. Manifests are themselves chunks and synchronize even for online-only files.
- **Versioned sync**: file versions have unique IDs, parent IDs, hybrid logical timestamps, device IDs, and signatures. Conflicts are resolved by ADR-0021 with ancestry-based deterministic last-writer-wins and preserved conflict copies.
- **Placement**: where each chunk lives (own devices + N peer shards), maintained by a placement/repair component that reacts to availability.
- **Repair loop**: monitors chunk availability (via challenges and heartbeat); re-uploads lost or under-replicated chunks to new peers.

## Network layer (open)

- NAT traversal (hole punching) with relay fallback.
- Relays see metadata only: who talks to whom, when, how much. Decide acceptable leakage.
- Push notification service needed for mobile wake-ups; design must survive it being unavailable.
- Remote access to the home node from outside the LAN reuses the same P2P transport (no port forwarding required for the basic path).

## Open questions

- Chunk size validation and possible content-defined chunking fallback (ADR-0015, spike S3).
- Home-node agent resource envelope and target-device validation on the ADR-0020 Raspberry Pi 3 baseline (spike S6).
- Automatic eviction policy for online-only cached chunks.
- Challenge shard grouping and unit (docs/06).
- Version and conflict-copy retention policy (ADR-0021, spike S8).

# 02 - Architecture

Status: draft. This page is the system overview and terminology map for the rest of the documentation. Detailed decisions remain in the linked ADRs.

## System overview

open-storage keeps an encrypted vault on the user's own devices and, optionally, on other storage peers. The official app and system file providers are the user surface. Sync, encryption, placement, integrity checking, and repair happen below that surface.

```mermaid
flowchart LR
  subgraph Own[User-controlled devices]
    Phone[Phone]
    Desktop[Desktop or laptop]
    Home[Home node]
  end
  subgraph Remote[Optional remote storage]
    Barter[Barter storage peers]
    Service[Service providers]
  end
  Directory[Directory servers]
  Relay[Relays and push helpers]

  Phone --- Desktop
  Phone --- Home
  Desktop --- Home
  Home --- Barter
  Desktop --- Barter
  Home --- Service
  Phone -. discovery .-> Directory
  Desktop -. discovery .-> Directory
  Phone -. transport .-> Relay
  Desktop -. transport .-> Relay
```

Solid links represent encrypted peer sync or storage transfer. Dotted links represent discovery or transport helpers. Directory servers never hold vault data or private keys. Relays and push helpers may see metadata, never plaintext or keys.

The home node is a peer with better availability, not a central server. It holds no keys that other user devices do not hold.

## Terms used in this documentation

### User data and sync

| Term | Meaning |
| --- | --- |
| Vault | The user's encrypted storage space: file and folder views, manifests, versions, and associated metadata. |
| Container | A folder or shared folder with its own data key. A single file can be modeled as a one-file container for key purposes. |
| Manifest | An encrypted, signed listing that maps a file or folder view to chunk references and wrapped content keys. Manifests are stored as chunks and sync even for online-only files. |
| File version | A unique version with parent version IDs, a content manifest reference, a hybrid logical timestamp, a device ID, and a device signature. |
| Conflict copy | A preserved losing version from concurrent edits under ADR-0021. |
| Available offline | Per-device state where chunks are stored locally and kept synchronized. Pinned content is not automatically evicted. |
| Online-only | Per-device state where the device keeps metadata and a placeholder but not the content chunks. Opening the file downloads it on demand. |
| Complete copy | At least one full copy in the user's own storage, on a device or home node. Selective sync must never silently remove the last complete copy. |

### Keys and encryption

| Term | Meaning |
| --- | --- |
| Recovery phrase | A 24-word BIP39-style phrase with an optional passphrase. It is the offline root of trust for setup and disaster restore. |
| Root key | Derived from the recovery phrase. Enrolled devices hold wrapped copies protected by their OS or hardware keystore. |
| Stable user identity keypair | Identifies the user across devices for sharing and directory records. Its public key remains stable across root rotation. |
| Per-device keypair | Hybrid keys unique to each device, used for authenticated key establishment and signatures. Devices never share a long-term device key. |
| Container key | Symmetric data key for a container, wrapped under parent keys up to the root key. |
| Content key | Random symmetric key for one chunk, wrapped under its container key. |
| Chunk blob | The stored form of a chunk: format and algorithm identifiers, nonce, ciphertext, and AEAD tag. |
| Chunk ID | SHA-256 of the chunk ciphertext. Container key rotation does not change chunk IDs. |

### Storage and network

| Term | Meaning |
| --- | --- |
| Chunk | A fixed-size 4 MiB plaintext chunk, provisional under ADR-0015. Only changed chunks need to be transferred after a file edit. |
| Home node | A headless Linux agent on an internet box, NAS, Raspberry Pi, mini-PC, or similar always-on device. It is a durability anchor and LAN hub. |
| Storage peer | Any node that stores encrypted chunk blobs, including own devices, barter peers, and service providers. Peers never receive plaintext or keys. |
| Replica | One stored copy of a chunk or placement unit on a peer. The provisional default is 4 remote replicas plus at least one complete user-owned copy. |
| Remote shard | The remote copy of a placement unit tracked by integrity challenges and repair. The exact challenge unit remains provisional. |
| Placement | The assignment of replicas to peers and failure domains, maintained by the placement and repair component. |
| Failure domain | An infrastructure boundary whose failure could affect multiple replicas, such as a home ISP, data center, or availability zone. |
| Repair loop | Detects unavailable or under-replicated data and re-places replicas to new peers. |
| Directory server | A discovery-only service holding signed, pseudonymous identity records. It never holds vault data or private keys. |
| Relay or push helper | A transport helper that may observe metadata such as peers, timing, and volume, but never plaintext or keys. |

See [Key management](03-key-management.md), [Sync protocol](04-sync-protocol.md), [Storage sharing](05-storage-sharing.md), and [Integrity challenges](06-integrity-challenges.md) for the detailed protocols.

## From file to stored data

```mermaid
flowchart LR
  File[File or folder view] --> Chunks[Plaintext chunks]
  Chunks --> Encrypt[Encryption and key wrapping]
  Encrypt --> Blob[Encrypted chunk blobs]
  Encrypt --> Manifest[Signed manifest and version]
  Blob --> Placement[Placement and replication]
  Manifest --> Placement
  Placement --> Peers[Own devices and storage peers]
```

The sync engine detects filesystem changes and creates a new signed version. The chunked store encrypts content locally. Placement then distributes encrypted blobs while preserving the complete-copy invariant. On-demand downloads use the same verified chunk protocol as normal sync.

## Device classes

| Class | Role | Notes |
| --- | --- | --- |
| Phone (iOS/Android) | Full sync client; thin storage provider at most | OS kills background network tasks; unreliable as a storage node |
| Desktop/laptop (Linux/Windows/macOS) | Full sync client; primary storage provider | Can be assumed online-ish for hours per day |
| Home node (internet box, NAS, Raspberry Pi, mini-PC) | Always-on provider and LAN hub | First-class device class in the MVP; see ADR-0005 |
| NAS/server (future) | Always-on provider, strongest durability contribution | Later phase |

Consequence: a user's own data must be redundant across at least one device class that is online daily. Phones are clients first. A home node is the ideal durability anchor: always on, on mains power, on the home LAN.

## The home node (internet boxes and friends)

Most users in France have an always-on box at home. Capabilities vary widely by model:

* **Freebox Delta and Ultra**: Freebox OS exposes a documented REST API and supports apps, VMs and Docker. Native or container-based integration is realistic.
* **Freebox Pop**: app support exists, but the VM-based Docker route is not available on the validated Pop V8 r1 with Freebox OS 4.13.1. Use the native package/binary path.
* **Orange Livebox, SFR Box, Bouygues Bbox**: closed platforms, no app ecosystem. Integration is NOT possible on the box itself.
* **NAS, Raspberry Pi, mini-PC, old PC**: ideal generic hosts for the same software.

Design consequence: we do not build per-operator box apps. We ship one **headless Linux agent** (the home node) with a small footprint (modest RAM/CPU, ARM-friendly), installable as:

1. A plain package/binary for Linux, the minimum installation path.
2. A Docker image where container support is available and validated, including supported Freebox models, NAS, and always-on Linux devices.

Freebox OS native packaging is a fast-follow after MVP, not a separate codebase.

### Minimum hardware profile

ADR-0020 sets the minimum reference at **Raspberry Pi 3 Model B class**: 1 GB RAM, a quad-core 1.2 GHz 64-bit CPU, microSD or USB storage sized for the required complete copy, and 100 Base Ethernet or an equivalent LAN. The software baseline is 64-bit ARMv8/AArch64 Linux with a native package/binary; Docker support requires separate validation.

The S6 planning budget is 512 MiB of RAM for the agent and its runtime within the device's 1 GB total, with no swap-dependent correctness. This is a provisional design budget, not a measured agent result. Model B+ devices are in the same reference class but do not change the minimum. Actual agent, container, storage, and network behavior remain subject to S6 validation.

Roles the home node plays:

* **Durability anchor**: the always-on replica of the vault; data placed there meets the "one online device" requirement even if all laptops are closed for a week.
* **LAN hub**: when phones and laptops are home, they sync against the box at LAN speed, avoiding mobile data and cloud round-trips.
* **Future storage-sharing provider**: an always-on node is the highest-quality contributor to the barter network (v2).
* **Preferred primary full copy** when selective sync is enabled (ADR-0012).

The home node runs the same chunked store, placement, and transport layers, minus the GUI. It is just a peer with better availability, not a special server: it holds no keys that other devices do not hold, and it must not become a single point of failure for confidentiality.

## Selective sync and chunk presence

The chunk store supports both local chunks and remote chunk references. A manifest entry can therefore represent either materialized content or an online-only placeholder.

* Per-device states are available offline and online-only (ADR-0012).
* Per-device presence is local cache metadata, not part of the signed vault manifest (ADR-0015).
* The complete-copy invariant requires at least one complete copy in the user's own storage, on a device or home node.
* On-demand download fetches missing chunk blobs through the same verified protocol as normal sync.
* Eviction applies only to online-only cached chunks, never to pinned available-offline content, and never to the last complete copy.

## Network layer (open)

* NAT traversal (hole punching) with relay fallback.
* Relays see metadata only: who talks to whom, when, how much. Decide acceptable leakage.
* Push notification service needed for mobile wake-ups; design must survive it being unavailable.
* Remote access to the home node from outside the LAN reuses the same P2P transport (no port forwarding required for the basic path).

## Open questions

* Chunk size validation and possible content-defined chunking fallback (ADR-0015, spike S3).
* Home-node agent resource envelope and target-device validation on the ADR-0020 Raspberry Pi 3 baseline (spike S6).
* Automatic eviction policy for online-only cached chunks.
* Challenge shard grouping and unit (docs/06).
* Version and conflict-copy retention policy (ADR-0021, spike S8).

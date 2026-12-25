# 02 - Architecture

Status: draft. This page is the system overview and terminology map for the rest of the documentation. ADR-0029 requires a remote storage provider and barter participation for phone-only setups, without requiring a complete copy on the phone. ADR-0030 defines the single direct-peer subscription service model.

## System overview

open-storage keeps an encrypted vault on the user's own devices and, when required or available, on remote storage peers. A phone is a sync client and optional pinned cache, not a required complete-copy device. A setup with only a phone must use a remote storage provider and participate in barter exchange under ADR-0029. The supported subscription service runs the open-storage peer agent, joins barter directly, and transfers bulk encrypted data directly with other storage peers without phone relay under ADR-0030. Desktop and home node are optional additional devices. The official app and system file providers are the user surface. Sync, encryption, placement, integrity checking, and repair happen below that surface.

```mermaid
flowchart LR
  subgraph Own[User-controlled devices]
    Phone[Phone or phone-only setup]
    Desktop[Optional desktop or laptop]
    Home[Optional home node]
  end
  subgraph Remote[Remote storage and barter peers]
    Barter[Barter storage peers]
    Subscription[Remote storage subscription]
  end
  Directory[Directory servers]
  Relay[Relays and push helpers]

  Phone --- Desktop
  Phone --- Home
  Desktop --- Home
  Home --- Barter
  Desktop --- Barter
  Home --- Subscription
  Desktop --- Subscription
  Subscription --- Barter
  Phone -. control .-> Subscription
  Phone -. control .-> Barter
  Phone -. on-demand .-> Subscription
  Phone -. on-demand .-> Barter
  Phone -. discovery .-> Directory
  Desktop -. discovery .-> Directory
  Phone -. transport .-> Relay
  Desktop -. transport .-> Relay
```

Solid links represent direct encrypted peer sync or bulk storage transfer when the peers are present. In particular, the subscription service and barter peers transfer bulk data directly under ADR-0030. For phone-only setups, the remote storage subscription and barter peers provide the required remote placement instead of a home node. Dotted control links represent enrollment, manifests, keys, and placement policy. Dotted on-demand links represent user-initiated downloads for local use, not a phone relay for peer-to-peer bulk transfer. Dotted discovery and transport links represent helpers. Directory servers never hold vault data or vault keys. Relays and push helpers may see metadata, never plaintext or vault keys.

When present, the home node is a peer with better availability, not a central server. It is optional and holds no keys that other user devices do not hold.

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
| Complete copy | A full set of encrypted chunks recoverable from the placement. It may be distributed across provider and barter peers and is not required on the phone. Selective sync must never silently remove the required recoverable placement. |

### Keys and encryption

| Term | Meaning |
| --- | --- |
| Recovery phrase | A 24-word BIP39-style phrase with an optional passphrase. It is the offline root of trust for setup and disaster restore. |
| Root key | Derived from the recovery phrase. Enrolled devices hold wrapped copies protected by their OS or hardware keystore. |
| Stable user identity keypair | Identifies the user across devices for sharing and directory records. Its public key remains stable across root rotation. |
| Per-device keypair | Hybrid keys unique to each device, used for authenticated key establishment and signatures. Devices never share a long-term device key. |
| Scoped storage-peer identity | A provider-operated service's own authentication keypair for storage, integrity, and barter operations. It is separate from vault keys and cannot decrypt vault data (ADR-0030). |
| Container key | Symmetric data key for a container, wrapped under parent keys up to the root key. |
| Content key | Random symmetric key for one chunk, wrapped under its container key. |
| Chunk blob | The stored form of a chunk: format and algorithm identifiers, nonce, ciphertext, and AEAD tag. |
| Chunk ID | SHA-256 of the chunk ciphertext. Container key rotation does not change chunk IDs. |

### Storage and network

| Term | Meaning |
| --- | --- |
| Chunk | A fixed-size 4 MiB plaintext chunk, provisional under ADR-0015. Only changed chunks need to be transferred after a file edit. |
| Home node | Optional headless Linux agent on an internet box, NAS, Raspberry Pi, mini-PC, or similar always-on device. When present, it can serve as a durability anchor and LAN hub. It is an optional self-hosted alternative, not a phone complete-copy requirement. |
| Remote storage subscription | Provider-operated open-storage peer agent, the only supported subscription type under ADR-0030. It participates directly in barter and transfers bulk encrypted data directly with other storage peers. Phone-only setups must use one together with barter participation. It never holds plaintext or vault keys and is never the sole copy. |
| Storage peer | Any node that stores encrypted chunk blobs, including own devices, barter peers, and service providers. Peers never receive plaintext or vault keys; a service's scoped peer identity key is separate (ADR-0030). |
| Replica | One stored copy of a chunk or placement unit on a peer. The effective replication policy depends on the setup; phone-only placements require review under ADR-0029. |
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

The sync engine detects filesystem changes and creates a new signed version. The chunked store encrypts content locally. Placement then distributes encrypted blobs while preserving recoverability and the phone-only provider and barter requirements. Storage peers can transfer bulk encrypted blobs directly under ADR-0030 without phone relay. On-demand downloads use the same verified chunk protocol as normal sync.

## Device classes

| Class | Role | Notes |
| --- | --- | --- |
| Phone (iOS/Android) | Sync client and optional storage provider | Phone-only setups default to online-only content and require a supported remote provider plus barter participation under ADR-0029 and ADR-0030 |
| Desktop/laptop (Linux/Windows/macOS) | Optional full sync client and storage provider | Optional additional device; can be assumed online-ish for hours per day |
| Home node (internet box, NAS, Raspberry Pi, mini-PC) | Optional always-on provider and LAN hub when present | Optional self-hosted alternative; see ADR-0029 |
| NAS/server (future) | Optional always-on provider, strongest durability contribution | Optional later-phase device |

A setup with only a phone is valid only when it includes a remote storage provider and barter participation under ADR-0029. The phone does not need to hold the complete vault. Additional devices and a home node can improve availability and durability when present.

## Home node and phone-only remote storage

Some users have an always-on box at home. A setup with only a phone must instead use a remote storage provider and barter participation under ADR-0029. A provider-operated instance of the same headless agent is the only supported remote subscription service type under ADR-0030, and it can participate in barter and transfer bulk data directly without phone relay. The home node remains an optional self-hosted alternative when suitable hardware is available.

Home node capabilities vary widely by model:

* **Freebox Delta and Ultra**: Freebox OS exposes a documented REST API and supports apps, VMs and Docker. Native or container-based integration is realistic.
* **Freebox Pop**: app support exists, but the VM-based Docker route is not available on the validated Pop V8 r1 with Freebox OS 4.13.1. Use the native package/binary path.
* **Orange Livebox, SFR Box, Bouygues Bbox**: closed platforms, no app ecosystem. Integration is NOT possible on the box itself.
* **NAS, Raspberry Pi, mini-PC, old PC**: ideal generic hosts for the same software.

Design consequence: we do not build per-operator box apps. We ship one **headless Linux agent** (the home node) with a small footprint (modest RAM/CPU, ARM-friendly), installable as:

1. A plain package/binary for Linux, the minimum installation path.
2. A Docker image where container support is available and validated, including supported Freebox models, NAS, and always-on Linux devices.

Freebox OS native packaging is a fast-follow after MVP, not a separate codebase.

### Minimum hardware profile

ADR-0020 sets the minimum reference at **Raspberry Pi 3 Model B class**: 1 GB RAM, a quad-core 1.2 GHz 64-bit CPU, microSD or USB storage sized for the replicas assigned to the node, and 100 Base Ethernet or an equivalent LAN. The software baseline is 64-bit ARMv8/AArch64 Linux with a native package/binary; Docker support requires separate validation.

The S6 planning budget is 512 MiB of RAM for the agent and its runtime within the device's 1 GB total, with no swap-dependent correctness. This is a provisional design budget, not a measured agent result. Model B+ devices are in the same reference class but do not change the minimum. Actual agent, container, storage, and network behavior remain subject to S6 validation.

When present, the home node can play these roles:

* **Durability anchor**: an always-on replica of the vault that can improve durability when other devices are closed.
* **LAN hub**: when phones and laptops are home, they sync against the box at LAN speed, avoiding mobile data and cloud round-trips.
* **Future storage-sharing provider**: an always-on node is the highest-quality contributor to the barter network (v2).
* **Optional full-copy replica** when selective sync is enabled; phone-only setups do not require one (ADR-0012, ADR-0029).

When present, the home node runs the same chunked store, placement, and transport layers, minus the GUI. It is just a peer with better availability, not a special server: it holds no keys that other devices do not hold, and it must not become a single point of failure for confidentiality.

## Selective sync and chunk presence

The chunk store supports both local chunks and remote chunk references. A manifest entry can therefore represent either materialized content or an online-only placeholder.

* Per-device states are available offline and online-only (ADR-0012).
* Per-device presence is local cache metadata, not part of the signed vault manifest (ADR-0015).
* Recoverability is protected through the placement. Phone-only setups must use a supported remote storage provider and barter participation under ADR-0029 and ADR-0030, without requiring a complete copy on the phone.
* On-demand download fetches missing chunk blobs through the same verified protocol as normal sync. Direct peer-to-peer bulk transfer, replication, repair, and barter do not require phone relay under ADR-0030.
* Eviction applies only to online-only cached chunks, never to pinned available-offline content, and must not remove the required recoverable placement.

## Network layer (open)

* NAT traversal (hole punching) with relay fallback.
* Relays see metadata only: who talks to whom, when, how much. Decide acceptable leakage.
* Push notification service needed for mobile wake-ups; design must survive it being unavailable.
* Remote access to the home node from outside the LAN reuses the same P2P transport (no port forwarding required for the basic path).

## Open questions

* Phone-only durability and recovery runbooks with a supported remote storage provider and barter participation, including provider outage, bankruptcy, barter churn, recovery-key handling, and direct service-to-barter repair while the phone is offline. Phone-only replication must be recalculated under ADR-0029 and ADR-0030.
* Scoped storage-peer identity enrollment, revocation, and delegation of autonomous barter or repair to subscription services (ADR-0030).
* Chunk size validation and possible content-defined chunking fallback (ADR-0015, spike S3).
* Home-node agent resource envelope and target-device validation on the ADR-0020 Raspberry Pi 3 baseline (spike S6).
* Automatic eviction policy for online-only cached chunks.
* Challenge shard grouping and unit (docs/06).
* Version and conflict-copy retention policy (ADR-0021, spike S8).

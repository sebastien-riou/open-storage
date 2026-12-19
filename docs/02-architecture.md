# 02 - Architecture

Status: draft

## Device classes

| Class | Role | Notes |
|---|---|---|
| Phone (iOS/Android) | Full sync client; thin storage provider at most | OS kills background network tasks; unreliable as a storage node |
| Desktop/laptop (Linux/Windows/macOS) | Full sync client; primary storage provider | Can be assumed online-ish for hours per day |
| NAS/server (future) | Always-on provider, strongest durability contribution | Later phase |

Consequence: a user's own data must be redundant across at least one device class that is online daily. Phones are clients first.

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

- **Chunked store**: files are split into fixed-size (or content-defined) chunks, e.g. 1-64 MB, encrypted individually, addressed by the hash of their ciphertext. Enables parallel transfer, incremental sync, and per-chunk integrity challenges.
- **Manifest**: an encrypted file listing, mapping a folder view to chunk references. Manifests are themselves chunks.
- **Placement**: where each chunk lives (own devices + N peer shards), maintained by a placement/repair component that reacts to availability.
- **Repair loop**: monitors chunk availability (via challenges and heartbeat); re-uploads lost or under-replicated chunks to new peers.

## Network layer (open)

- NAT traversal (hole punching) with relay fallback.
- Relays see metadata only: who talks to whom, when, how much. Decide acceptable leakage.
- Push notification service needed for mobile wake-ups; design must survive it being unavailable.

## Open questions

- Content-defined chunking (dedup-friendly) vs fixed-size (simpler)? Note: cross-user dedup conflicts with privacy (confirming-attack); default should be NO cross-user dedup.
- Sync engine: full CRDT, or last-writer-wins with version history per file?

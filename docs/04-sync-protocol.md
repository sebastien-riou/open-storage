# 04 - Sync protocol (own devices)

Status: draft

## Model

- A folder or vault is represented by a manifest tree. Each device publishes manifest updates signed by its device key; other devices pull and verify.
- Sync is bidirectional, asynchronous, and assumes devices are rarely online at the same time. No device is special; any connected subset converges.
- Selective sync (ADR-0012) allows some devices to keep only online-only placeholders instead of all content.
- Chunk format and identifiers are defined in ADR-0015. Per-device presence is local cache metadata, not part of the signed vault manifest.

## Device states and the complete-copy invariant

Each file or folder has a per-device state:

- **Available offline**: chunks are stored locally and kept synchronized. Pinned content is never automatically evicted.
- **Online-only**: the device stores metadata and a placeholder, but not the content chunks. Opening the file downloads it on demand.

The primary full-copy device defaults to available offline. Other devices default existing content to online-only. Users can mark files or folders available offline on any device.

At least one complete copy must exist in the user's own storage, on a device or home node. The app designates a primary copy and protects it from eviction. If no complete copy exists, the app warns the user and offers to pin content on another device or use a home node. Selective sync must never silently remove the last complete copy.

## Change detection

- Watch filesystem events where available (inotify, FSEvents, ReadDirectoryChangesW) plus periodic full scans as fallback, including on mobile.
- Chunk-level diffs use fixed-size chunks from ADR-0015: only changed chunks are transferred. Insertions into large files may require re-chunking subsequent chunks.
- Manifests, renames, deletions, and placeholder state synchronize even when content is online-only.

## Selective sync behavior

- **Online-only files**: opening a file fetches missing chunk blobs from any reachable peer using the normal verified chunk protocol. Downloads can be cancelled and resumed. Offline devices show a placeholder and cannot edit the file.
- **Available offline files**: chunks remain local and synchronize automatically when the device is online.
- **Creating or editing**: requires local chunks. An online-only file must be downloaded first; if it cannot be downloaded, editing is blocked.
- **Eviction**: only online-only cached chunks may be evicted for disk pressure or a manual free-up-space action. Available offline content is never automatically evicted, and the last complete copy is protected.

## Conflict resolution (ADR pending)

Options:

1. Last-writer-wins with timestamps plus kept conflict copy files. Simple and understandable.
2. Version vectors per file with explicit conflict UI. More correct, more complex.
3. CRDTs per file type, such as text merging. Best UX but a large engineering cost.

Lean towards option 1 for v1 with robust version history; revisit per-file-type CRDTs later. An online-only placeholder follows the latest manifest. A previously cached version edited offline becomes a conflict copy.

## Mobile constraints

- iOS: background execution is limited; use background refresh, push triggers, and opportunistic sync on app open, charging, or Wi-Fi.
- Android: similar, with Doze mode; use WorkManager and offer a persistent-notification always-syncing mode for power users.
- Sync must be correct even if a device only comes online once a week. Convergence matters more than speed.
- On-demand downloads must respect app background limits and metered-network policies.

## Bandwidth and metering

- Detect metered connections and allow per-network policies, such as syncing photos only on Wi-Fi.
- Respect OS low-power modes.
- User-initiated on-demand downloads follow the same metered-network rules.

## Open questions

- Default selective-sync UI: per folder, per file, or both.
- Automatic eviction thresholds and whether users can disable them.
- Whether the home node should be the preferred primary full-copy device when present.
- Conflict resolution decision in the pending ADR.

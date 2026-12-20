# 04 - Sync protocol (own devices)

Status: draft

## Model

- A folder or vault is represented by a manifest tree. Each device publishes manifest updates signed by its device key; other devices pull and verify.
- Sync is bidirectional, asynchronous, and assumes devices are rarely online at the same time. No device is special; any connected subset converges.
- Selective sync (ADR-0012) allows some devices to keep only online-only placeholders instead of all content.
- Chunk format and identifiers are defined in ADR-0015. Per-device presence is local cache metadata, not part of the signed vault manifest.
- Conflict resolution is defined in ADR-0017: versioned last-writer-wins with conflict copies.

## Device states and the complete-copy invariant

Each file or folder has a per-device state:

- **Available offline**: chunks are stored locally and kept synchronized. Pinned content is never automatically evicted.
- **Online-only**: the device stores metadata and a placeholder, but not the content chunks. Opening the file downloads it on demand.

The primary full-copy device defaults to available offline. Other devices default existing content to online-only. Users can mark files or folders available offline on any device.

At least one complete copy must exist in the user's own storage, on a device or home node. The app designates a primary copy and protects it from eviction. If no complete copy exists, the app warns the user and offers to pin content on another device or use a home node. Selective sync must never silently remove the last complete copy.

## Change detection

- Watch filesystem events where available (inotify, FSEvents, ReadDirectoryChangesW) plus periodic full scans as fallback, including on mobile.
- Chunk-level diffs use fixed-size chunks from ADR-0015: only changed chunks are transferred. Insertions into large files may require re-chunking subsequent chunks.
- Manifests, renames, deletions, version history, and placeholder state synchronize even when content is online-only.

## Selective sync behavior

- **Online-only files**: opening a file fetches missing chunk blobs from any reachable peer using the normal verified chunk protocol. Downloads can be cancelled and resumed. Offline devices show a placeholder and cannot edit the file.
- **Available offline files**: chunks remain local and synchronize automatically when the device is online.
- **Creating or editing**: requires local chunks. An online-only file must be downloaded first; if it cannot be downloaded, editing is blocked.
- **Eviction**: only online-only cached chunks may be evicted for disk pressure or a manual free-up-space action. Available offline content is never automatically evicted, and the last complete copy is protected.

## Conflict resolution (ADR-0017)

- Each file version has a parent version ID, content manifest reference, hybrid logical clock timestamp, device ID, and device signature.
- Sequential versions are applied in order. Concurrent versions with the same parent but different content are detected during merge.
- The winner is selected by hybrid logical clock timestamp with device ID as deterministic tie-breaker. The losing version is preserved as a conflict copy in a reserved conflicts area and in version history.
- Hybrid logical clocks avoid reliance on wall-clock accuracy. Device signatures provide attribution.
- Delete versus edit: deletion applies to the main view, but the edited version is preserved as a conflict copy for restore.
- Rename and edit conflicts use the same ordering rule for names and content versions. Folder metadata uses the same rule; folder contents merge recursively.
- Online-only placeholders reference the latest manifest. Editing an older cached version offline follows the normal concurrency rules, and the losing version is preserved as a conflict copy.
- Conflict copies and version history are retained according to vault policy. Synchronization never automatically deletes a referenced conflict copy.

## Mobile constraints

- The official mobile app is storage-only and does not expose an editor, but it must expose the vault as a system-visible storage location. Android uses a SAF `DocumentsProvider`; iOS uses a File Provider extension. Visibility in the system picker or Files app does not imply that every third-party explorer supports the provider.
- A regular explorer or external editor can open and modify files through the provider with user authorization. Reading an online-only file requires materializing local chunks first. Provider writes become versions under ADR-0017, are persisted to an outbox, and synchronize eventually.
- The provider or extension may need to run on demand when another app requests content while the main app is backgrounded. Continuous background sync is not required. Fetch manifests on app open and download chunks on demand; optional background tasks and push notifications are not correctness requirements. See [S1](../spikes/S1/README.md).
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
- Version and conflict-copy retention policy.
- Mobile provider choice and minimum OS versions: Android `DocumentsProvider` and the iOS File Provider extension type.
- Third-party explorer and editor compatibility with each mobile provider.

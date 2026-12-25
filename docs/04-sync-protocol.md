# 04 - Sync protocol and storage transfer

Status: draft. Direct storage-peer bulk transfer is defined by ADR-0030.

## Model

- A folder or vault is represented by a manifest tree. Each device publishes manifest updates signed by its device key; other devices pull and verify.
- Sync is bidirectional, asynchronous, and assumes devices are rarely online at the same time. No device is special; any connected subset converges.
- Selective sync (ADR-0012) allows some devices to keep only online-only placeholders instead of all content.
- Chunk format and identifiers are defined in ADR-0015. Per-device presence is local cache metadata, not part of the signed vault manifest.
- Conflict resolution is defined in ADR-0021, which supersedes ADR-0017: ancestry-based versioned last-writer-wins with deterministic tie-breakers and conflict copies.

## Storage peer bulk transfer

Under ADR-0030, a supported subscription service and other storage peers can transfer encrypted bulk data, replicate, repair, and participate in barter directly. The phone is not a relay for these peer-to-peer transfers. User-initiated on-demand downloads to the phone remain a separate path for local use.

## Device states and recoverability

Each file or folder has a per-device state:

- **Available offline**: chunks are stored locally and kept synchronized. Pinned content is never automatically evicted.
- **Online-only**: the device stores metadata and a placeholder, but not the content chunks. Opening the file downloads it on demand.

When another user-owned device or home node is available, the primary full-copy device defaults to available offline and other devices default existing content to online-only. A phone-only setup defaults existing content to online-only and does not designate the phone as a complete copy. Users can mark files or folders available offline on any device.

The app protects recoverability rather than requiring a complete copy on every setup. For setups with a user-owned complete copy, selective sync must never silently remove the last one. A phone-only setup must enroll a supported remote storage provider and participate in barter exchange under ADR-0029 and ADR-0030, and the vault must remain recoverable from that remote placement.

## Change detection

- Watch filesystem events where available (inotify, FSEvents, ReadDirectoryChangesW) plus periodic full scans as fallback, including on mobile.
- Chunk-level diffs use fixed-size chunks from ADR-0015: only changed chunks are transferred. Insertions into large files may require re-chunking subsequent chunks.
- Manifests, renames, deletions, version history, and placeholder state synchronize even when content is online-only.

## Selective sync behavior

- **Online-only files**: opening a file fetches missing chunk blobs from any reachable peer using the normal verified chunk protocol. Downloads can be cancelled and resumed. Offline devices show a placeholder and cannot edit the file. This user-initiated on-demand download is distinct from direct peer-to-peer bulk transfer, replication, repair, and barter under ADR-0030, which do not require the phone to relay data.
- **Available offline files**: chunks remain local and synchronize automatically when the device is online.
- **Creating or editing**: requires local chunks. An online-only file must be downloaded first; if it cannot be downloaded, editing is blocked.
- **Eviction**: only online-only cached chunks may be evicted for disk pressure or a manual free-up-space action. Available offline content is never automatically evicted, and the required recoverable placement is protected. Phone-only setups follow ADR-0029 and ADR-0030 instead of requiring a phone complete copy.

## Conflict resolution (ADR-0021, superseding ADR-0017)

- Each file version has a unique version ID, parent version ID, content manifest reference, hybrid logical clock timestamp, device ID, and device signature.
- Sequential versions are applied in order. Two versions are concurrent when neither is an ancestor of the other. Merge the current DAG heads, including heads with different immediate parents.
- For concurrent edited heads, the winner is selected by hybrid logical clock `(physical, logical)`, then device ID, then version ID. Version ID is only the final safety tie-breaker. Losing edited heads are preserved as conflict copies and in version history.
- Hybrid logical clocks provide deterministic causal ordering, not accurate wall-clock recency. NTP, PTP, or another time source is optional for improving timestamps and monitoring skew, but is not a correctness dependency. Residual skew can affect the concurrent winner without affecting deterministic convergence.
- For concurrent delete and edit heads, deletion applies to the main view and edited heads are preserved as conflict copies. A sequential edit whose parent is a deletion resurrects the file: the later edit becomes the main head.
- Rename and edit conflicts use the same ordering rule for names and content versions. Folder metadata uses the same rule; folder contents merge recursively.
- Online-only placeholders reference the winning manifest. Editing requires local chunks. Editing an older cached version offline follows the normal concurrency rules, and losing versions are preserved as conflict copies.
- Conflict copies and version history are retained according to vault policy. Synchronization never automatically deletes a referenced conflict copy.

## Mobile constraints

- The official mobile app is storage-only and does not expose an editor, but it must expose the vault as a system-visible storage location. Android uses a SAF `DocumentsProvider`; iOS uses a File Provider extension. Visibility in the system picker or Files app does not imply that every third-party explorer supports the provider.
- A regular explorer or external editor can open and modify files through the provider with user authorization. Reading an online-only file requires materializing local chunks first. Provider writes become versions under ADR-0021, are persisted to an outbox, and synchronize eventually.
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
- Delegation of autonomous repair and barter decisions to a subscription service while the phone is offline (ADR-0030).
- Version and conflict-copy retention policy.
- Mobile provider choice and minimum OS versions: Android `DocumentsProvider` and the iOS File Provider extension type.
- Third-party explorer and editor compatibility with each mobile provider.

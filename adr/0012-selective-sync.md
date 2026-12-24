# ADR-0012: Selective sync with on-demand files and a complete-copy invariant

Status: accepted; local complete-copy invariant superseded by ADR-0029

## Context

Requiring every device to store the entire vault wastes disk space and makes phones impractical. Users need some devices to keep only placeholders and download files on demand, while allowing important files or folders to remain available offline. The durability model still requires at least one complete copy in the user's own storage.

## Decision

1. **Per-device file states.** Each file or folder is either available offline on a device or online-only. Available offline means chunks are stored locally and kept synchronized. Online-only means the device keeps metadata and a placeholder, but not the content chunks.
2. **Defaults.** The primary full-copy device stores the vault available offline. Other devices default existing content to online-only and download it on demand. Users can mark files or folders available offline on any device.
3. **Complete-copy invariant.** At least one complete copy must exist in the user's own storage, on a device or home node. The app designates a primary copy and protects it from eviction. If no complete copy exists, the app warns the user and offers to pin content on another device or use a home node. Selective sync must never silently remove the last complete copy.
4. **On-demand download.** Opening an online-only file fetches its missing chunks from any reachable peer using the normal verified chunk protocol. The file is then materialized and cached according to the user's policy. Offline devices show the placeholder and cannot edit the file until it is downloaded.
5. **Editing requires local chunks.** Creating or editing a file requires its chunks on that device. An online-only file must be downloaded first; if it cannot be downloaded, editing is blocked.
6. **Eviction rules.** Only online-only cached chunks may be evicted to reclaim space. Available offline content is never automatically evicted. The complete-copy safeguard applies to automatic eviction and manual free-up-space actions.
7. **Metadata synchronization.** Manifests, renames, deletions, and placeholder state synchronize regardless of content presence. Chunk content synchronizes only when available offline or fetched on demand.

## Consequences

- The manifest and placement layers must track both chunk references and per-device presence.
- The sync engine needs partial materialization, cancellable downloads, and offline placeholders.
- The UI must clearly distinguish available offline from online-only files and show local versus remote storage usage.
- Conflict handling remains last-writer-wins with conflict copies; an online-only placeholder follows the latest manifest, while a previously cached version edited offline becomes a conflict copy.
- Durability and integrity challenges continue to protect remote chunks; selective sync changes caching, not the encryption or placement guarantees.

# ADR-0017: Versioned last-writer-wins with conflict copies

Status: accepted

## Context

Devices synchronize asynchronously and may edit the same file while offline. Pure timestamp last-writer-wins loses data and depends on accurate wall clocks. The sync model needs deterministic convergence, device attribution, conflict preservation, and compatibility with selective sync.

## Decision

1. **Versioned file model.** Each file version has a parent version ID, content manifest reference, hybrid logical clock timestamp, device ID, and device signature. Version history forms a directed acyclic graph.
2. **Merge rules.** Sequential versions are applied in order. Concurrent versions, meaning versions with the same parent but different content, are detected during merge. The winner is selected by hybrid logical clock timestamp with device ID as deterministic tie-breaker. The losing version is preserved as a conflict copy in a reserved conflicts area and in version history.
3. **Clock handling.** Hybrid logical clocks order versions without relying on wall-clock accuracy. Device ID breaks ties. Device signatures provide attribution; they are not trusted as a wall-clock source.
4. **Delete versus edit.** Deletion applies to the main view, but the edited version is preserved as a conflict copy so it can be restored. Rename and edit conflicts use the same ordering rule for names and content versions.
5. **Selective sync compatibility.** Online-only placeholders reference the latest manifest. Editing requires local chunks. If a device edits an older cached version offline, the normal concurrency rules apply and the losing version is preserved as a conflict copy.
6. **Folder operations.** Folder metadata uses the same ordering rule. Folder contents are merged recursively.
7. **Retention.** Conflict copies and version history are retained according to vault policy. Synchronization never automatically deletes a referenced conflict copy.

## Consequences

- Convergence is deterministic without relying on wall-clock accuracy.
- Some concurrent edits produce conflict copies instead of automatic merging. This is acceptable for v1.
- The manifest and version format must support parent IDs, hybrid logical timestamps, device IDs, signatures, and history.
- Per-file-type CRDT merging can be added later through a new ADR. It would change conflict handling for supported file types.
- Spike S8 validates clock skew, concurrent edits, delete/edit cases, and online-only cached versions.

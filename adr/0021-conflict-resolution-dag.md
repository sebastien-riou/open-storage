# ADR-0021: Conflict resolution uses DAG ancestry and deterministic tie-breakers

Status: accepted (supersedes ADR-0017)

## Context

ADR-0017 introduced parent-linked versions, hybrid logical clock timestamps, device IDs, and conflict copies. Spike S8 exposed four specification gaps: same-immediate-parent concurrency was too narrow for DAG branches, sequential delete-then-edit resurrection was unspecified, physical clock skew could affect the concurrent winner, and identical HLC/device events needed a final tie-breaker.

This ADR records the reviewed decisions. ADR-0017 remains an immutable historical record and is superseded by this ADR.

## Decision

1. **Version model.** Each file version has a unique version ID, parent version ID, content manifest reference, hybrid logical clock timestamp, device ID, and device signature. Version history forms a directed acyclic graph.
2. **Concurrency.** Two versions are concurrent when neither is an ancestor of the other. Merge the current DAG heads; a shared immediate parent is not required. A single head is applied sequentially, while multiple heads are resolved as concurrent versions.
3. **Ordering.** For concurrent edited heads, select the winner by hybrid logical clock `(physical, logical)`, then device ID, then version ID. Version ID is only the final safety tie-breaker and must be unique. Losing edited heads are preserved as conflict copies and in version history.
4. **Delete and edit.** For concurrent delete and edit heads, deletion controls the main view and edited heads are preserved as conflict copies. If multiple delete heads exist, use the same ordering to select the main deletion. A sequential edit whose parent is a deletion resurrects the file: the later edit becomes the main head, and prior conflict copies remain retained. Explicit recreation is not required for this case.
5. **Clock handling.** Hybrid logical clocks provide deterministic causal ordering, not accurate wall-clock recency. NTP, PTP, or another time source may be used opportunistically to improve physical timestamps and monitor skew, but synchronized time is not a correctness dependency. Residual skew can change which concurrent edit wins without changing deterministic convergence or conflict preservation.
6. **Selective sync, folders, and retention.** Online-only placeholders follow the winning manifest, and editing requires local chunks. Older cached edits follow the concurrency rules above. Folder metadata uses the same ordering and folder contents merge recursively. Conflict copies and version history remain subject to vault retention policy, and synchronization never automatically deletes a referenced conflict copy.

## Consequences

- Different-parent DAG branches resolve instead of returning unresolved.
- Sequential delete-then-edit resurrection is intentional; later edits can make a deleted file visible again while history remains available.
- The version format must support unique version IDs and the final version-ID tie-breaker. Device signatures remain attribution mechanisms, not wall-clock sources.
- The S8 `dag_ancestry` reference extension becomes the normative merge rule. The strict same-parent mode is retained only as historical spike evidence.
- Time synchronization can improve timestamp quality and observability, but residual clock skew remains a documented limitation.
- Per-file-type CRDT merging remains deferred to a separate ADR.

## S8 review mapping

| Finding | Resolution |
|---|---|
| S8-F1 | Decision 2: concurrency is based on DAG ancestry. |
| S8-F2 | Decision 4: a later sequential edit resurrects the file. |
| S8-F3 | Decision 5: optional time synchronization with documented residual skew. |
| S8-F4 | Decision 3: version ID is the final safety tie-breaker. |

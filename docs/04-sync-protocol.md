# 04 - Sync protocol (own devices)

Status: draft

## Model

- A folder (or the whole vault) is represented by a manifest tree. Each device publishes manifest updates signed by its device key; other devices pull and verify.
- Sync is bidirectional, asynchronous, and assumes devices are rarely online at the same time. No device is special; any connected subset converges.

## Change detection

- Watch filesystem events where available (inotify, FSEvents, ReadDirectoryChangesW) plus periodic full scans as fallback (mobile).
- Chunk-level diffs: only changed chunks are transferred.

## Conflict resolution (open decision)

Options:

1. Last-writer-wins with timestamps + kept "conflict copy" files. Simple, understandable.
2. Version vectors per file with explicit conflict UI. More correct, more complex.
3. CRDTs per file type (text merging). Best UX, big engineering cost.

Lean towards option 1 for v1 with robust version history; revisit per-file-type CRDTs later (e.g. plain text files).

## Mobile constraints

- iOS: background execution is limited; use background refresh, push triggers, and opportunistic sync on app open / charging / Wi-Fi.
- Android: similar, with Doze mode; use WorkManager, and offer a persistent-notification "always syncing" mode for power users.
- Sync must be correct even if a device only comes online once a week. Convergence matters more than speed.

## Bandwidth and metering

- Detect metered connections; allow per-network policies (sync photos only on Wi-Fi).
- Respect OS low-power modes.

## Open questions

- Selective folder sync UI.
- Handling of very large files (streaming chunking while file is being written; stable-ize before upload).

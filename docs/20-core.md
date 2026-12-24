# Core

## Status

Skeleton for the shared protocol, cryptography, and storage implementation. ADR-0025 selects Rust for the reference implementation.

## Goals

- Define language-independent protocol and format specifications.
- Provide a Rust reference implementation.
- Keep cryptography behind the ADR-0009 abstraction.

## Sections to complete

- Protocol overview
- Chunking and store format
- Cryptography and key wrapping
- Sync and conflict resolution
- Rust crate layout
- FFI boundary for desktop and mobile
- Testing and conformance vectors

## Related documents

- [Sync protocol](04-sync-protocol.md)
- [Key management](03-key-management.md)
- [Chunking ADR](https://github.com/sebastien-riou/open-storage/blob/main/adr/0015-chunking-and-store-format.md)

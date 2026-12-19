# open-storage

Encrypted, distributed storage for the masses: your devices, kept in sync, with zero-knowledge encryption, and an optional barter-based storage sharing network.

## Status

**Design phase.** User documentation is written before any real code. Feasibility studies ("spikes") are allowed.

## Documentation

- [Vision](docs/00-vision.md)
- [Threat model](docs/01-threat-model.md)
- [Architecture](docs/02-architecture.md)
- [Key management](docs/03-key-management.md)
- [Sync protocol](docs/04-sync-protocol.md)
- [Storage sharing](docs/05-storage-sharing.md)
- [Integrity challenges](docs/06-integrity-challenges.md)
- [MVP scope](docs/07-mvp-scope.md)
- [Non-goals](docs/08-non-goals.md)

## Architecture Decision Records

See [ADR index](adr/0001-record-architecture-decisions.md). Notable decisions:

- ADR-0002: docs before code
- ADR-0003: MVP is sync-only, sharing stubbed
- ADR-0004: barter model, no payments

## Feasibility spikes

See [spikes/](spikes/README.md).

# open-storage

Encrypted, distributed storage for the masses: your devices, kept in sync, with zero-knowledge encryption, selective sync, barter-based storage sharing required for phone-only setups, managed storage services from independent providers, directory-based discovery, and easy file/folder sharing.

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
- [Sharing files and folders](docs/09-sharing.md)
- [Service providers](docs/10-service-providers.md)
- [Durability model](docs/11-durability-model.md)
- [Failure-domain placement](docs/12-failure-domain-placement.md)
- [Failure-domain wire format](docs/13-failure-domain-wire-format.md)

## Architecture Decision Records

See [ADR index](adr/0001-record-architecture-decisions.md). Notable decisions:

- ADR-0002: docs before code
- ADR-0003: MVP is sync-only, sharing stubbed; phone-only durable setup deferred by ADR-0029
- ADR-0004: barter model, no payments
- ADR-0005: home node device class, superseded by ADR-0029
- ADR-0006: envelope encryption with per-container keys; key wrapping is the only sharing primitive
- ADR-0007: snapshot bundles at MVP, identity shares as fast-follow
- ADR-0008: post-quantum cryptography from day one, hybrid schemes per EU guidance
- ADR-0009: crypto-agility as a format and process requirement
- ADR-0010: recovery phrase as root of trust; QR enrollment without raw root keys
- ADR-0011: service providers may operate storage for subscribers; official app remains the client; single direct-peer model amended by ADR-0030
- ADR-0012: selective sync with on-demand files; local complete-copy invariant amended by ADR-0029
- ADR-0013: discovery-only directory servers with signed pseudonymous identity records and a stable user identity key
- ADR-0014: negotiable replication and integrity-checking policy
- ADR-0015: fixed-size chunks and versioned chunk store format
- ADR-0016: AES-256-GCM as the default chunk encryption suite
- ADR-0017: versioned last-writer-wins with hybrid logical timestamps and preserved conflict copies (superseded by ADR-0021)
- ADR-0018: default remote replication factor 4 where a user-owned complete copy exists; phone-only review under ADR-0029
- ADR-0021: ancestry-based conflict resolution with deterministic tie-breakers
- ADR-0022: failure-domain-aware replica placement
- ADR-0023: registry-issued failure-domain IDs and independent attestation for strict external placement
- ADR-0029: phone-only setups require a remote storage provider and barter participation, without a complete copy on the phone
- ADR-0030: subscription services run the open-storage peer agent, join barter directly, and transfer bulk data without phone relay

## Feasibility spikes

See [spikes/](spikes/README.md).


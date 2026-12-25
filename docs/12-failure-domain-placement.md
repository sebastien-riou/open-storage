# 12 - Failure-domain placement metadata and records

Status: draft. Implements ADR-0022 and ADR-0023, with phone-only placement amended by ADR-0029 and the direct peer service model in ADR-0030. Logical schema; canonical wire encoding is in docs/13.

## Scope

ADR-0022 requires distinct failure domains for replicas when strict placement is requested. This document defines the logical fields for peer advertisements, domain attestations, placement requests, and placement records. It does not change chunk format v1 (ADR-0015) or the signed vault manifest.

Subscription service peers use the scoped storage-peer identity defined in ADR-0030. That identity authenticates storage and barter operations but carries no vault keys or recovery material.

See [spike S9](../spikes/S9/README.md), [spike S10](../spikes/S10/README.md), and [spike S11](../spikes/S11/README.md) for correlated-failure durability results.

## Peer failure-domain advertisement

Each storage peer advertises a versioned, signed record. User-owned devices use the same fields locally without a directory record.

| Field | Required | Meaning |
|---|---|---|
| schema_version | yes | Version of this advertisement structure. |
| subject | yes | Signature algorithm identifier and public key for the peer identity. |
| failure_domains | yes | Non-empty list when known; empty means unknown. Each item contains domain_kind (data_center, availability_zone, asn, home_isp, or other), a 16-byte opaque domain_id, and optional detail. Strict external placement requires a registry-issued ID. |
| expires_at | yes | Expiry after which the advertisement is unknown. |
| attestation_id | no | SHA-256 attestation ID. Required for strict external placement under ADR-0023. |
| signature | yes | Signature over the canonical advertisement. |

## Domain ID issuance and attestation

ADR-0023 defines the trust model:

- Strict external placement uses registry-issued opaque domain IDs rather than peer-chosen IDs.
- A registry publishes signed attestations binding the subject public identity to domain IDs and kinds.
- Strict external placement requires at least one independent attestation and no conflicting trusted assertion. Self-declared metadata alone is best-effort.
- A registry operated by the storage peer or its provider does not count as independent attestation for that peer.
- Missing, expired, revoked, or conflicting trusted assertions fail closed for strict placement. The app must warn and require explicit acceptance of a weaker policy or another peer.
- User-owned devices may use local home/ISP classification, and their domain sets remain part of collision checks.

## Placement request

A placement request carries the existing replication and checking policy from ADR-0014 and ADR-0018 plus:

| Field | Meaning |
|---|---|
| placement_unit | Chunk ID or future erasure-coded fragment-set ID. |
| failure_domain_policy | strict or best_effort. Strict is the default request under ADR-0022. |
| excluded_domain_ids | Domain IDs already used by other replicas of the placement unit, including all user-owned replicas. |
| replication_factor | Requested total replica count under ADR-0014 and ADR-0018. |
| check_interval_seconds | Requested base checking interval; jitter is applied by the client. |

A provider accepts, negotiates, or refuses under ADR-0014. A strict request cannot be accepted when the provider's advertised domain set intersects the excluded set, is unknown, or lacks required independent attestation.

## Placement record

The owner maintains one record per replica:

| Field | Meaning |
|---|---|
| placement_unit | Chunk ID or fragment-set ID. |
| replica_id | Stable identifier for this replica within the placement unit. |
| subject | Stable peer identity and public key. |
| failure_domain_ids | Domain set advertised by the peer when the replica was placed. |
| failure_domain_policy | Effective policy, not silently downgraded. |
| metadata_expires_at | Expiry of the peer's domain advertisement and attestation. |
| recorded_at | Placement or last repair time. |

These are owner-side placement and repair records, not chunk blob fields. If synchronized between the user's devices, they must be encrypted and signed under the existing vault metadata rules.

## Placement and repair rules

1. Strict placement requires pairwise-disjoint domain sets across all replicas, including all user-owned replicas.
2. Strict external placement also requires valid independent attestation under ADR-0023.
3. Empty, expired, invalid, or conflicting domain metadata is unknown and does not satisfy strict placement.
4. Best-effort placement may accept collisions or self-declared metadata only after explicit user acceptance.
5. Repair refreshes expired metadata and re-places replicas when domain sets intersect or a peer fails.
6. Erasure coding, if introduced, applies the same rule to fragments in one placement unit.

## Trust and privacy

Registry issuance and signatures reduce accidental collisions and peer-chosen Sybil IDs, but they do not prove infrastructure truth or eliminate collusion. Independent attestation requires a trust model for registries. Opaque domain IDs limit exposure; directory metadata caveats from ADR-0013 still apply.

## MVP scope

Own-device placements can use home/ISP classification in the MVP. Strict external placement becomes relevant when storage sharing or service providers are enabled.

## Open questions

- Registry operational details, evidence requirements, and revocation distribution.
- Hybrid signature suite encoding inside the opaque signature field.
- Whether placement records synchronize between devices and how stale records are handled.
- Analytical full-size vault model for cross-chunk correlated durability with repair (S11).

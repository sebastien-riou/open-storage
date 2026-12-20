# 12 - Failure-domain placement metadata and records

Status: draft. Implements ADR-0022. Logical schema only; wire encoding is deferred.

## Scope

ADR-0022 requires distinct failure domains for replicas when strict placement is requested. This document defines the logical fields for peer advertisements, placement requests, and placement records. It does not change chunk format v1 (ADR-0015) or the signed vault manifest.

See [spike S9](../spikes/S9/README.md) for correlated-failure durability results.

## Peer failure-domain advertisement

Each storage peer advertises a versioned, signed record. User-owned devices use the same fields locally without a directory record.

| Field | Required | Meaning |
|---|---|---|
| schema_version | yes | Version of this advertisement structure. |
| failure_domains | yes | Non-empty list when known; empty means unknown. Each item contains domain_id and domain_kind. |
| domain_kind | yes | data_center, availability_zone, asn, home_isp, or other. |
| domain_detail | no | Optional human-readable detail. Exact infrastructure identifiers are not required. |
| attestation | no | Optional reference to independent attestation. Absence means self-declared metadata. |
| expires_at | yes | Expiry after which the advertisement is unknown. |

The record is signed by the peer's stable identity key with the algorithm identifiers from ADR-0013. A canonical signed encoding is required before interoperability testing.

A peer can belong to several correlation layers. For example, {dc-17, asn-64500} and {dc-17} collide because they share dc-17. domain_id values are opaque; clients compare equality only.

## Placement request

A placement request carries the existing replication and checking policy from ADR-0014 and ADR-0018 plus:

| Field | Meaning |
|---|---|
| placement_unit | Chunk ID or future erasure-coded fragment-set ID. |
| failure_domain_policy | strict or best_effort. Strict is the default request under ADR-0022. |
| excluded_domain_ids | Domain IDs already used by other replicas of the placement unit, including the user's complete copy. |

A provider accepts, negotiates, or refuses under ADR-0014. A strict request cannot be accepted when the provider's advertised domain set intersects the excluded set or is unknown.

## Placement record

The owner maintains one record per replica:

| Field | Meaning |
|---|---|
| placement_unit | Chunk ID or fragment-set ID. |
| replica_id | Stable identifier for this replica within the placement unit. |
| peer_id | Stable peer identity. |
| failure_domain_ids | Domain set advertised by the peer when the replica was placed. |
| failure_domain_policy | Effective policy, not silently downgraded. |
| metadata_expires_at | Expiry of the peer's domain advertisement. |
| recorded_at | Placement or last repair time. |

These are owner-side placement/repair records, not chunk blob fields. If synchronized between the user's devices, they must be encrypted and signed under the existing vault metadata rules.

## Placement and repair rules

1. Strict placement requires pairwise-disjoint domain sets across all replicas, including user-owned copies.
2. Empty, expired, or invalid domain metadata is unknown and does not satisfy strict placement.
3. Best-effort placement may accept collisions only after explicit user acceptance.
4. Repair refreshes expired metadata and re-places replicas when domain sets intersect or a peer fails.
5. Erasure coding, if introduced, applies the same rule to fragments in one placement unit.

## Trust and privacy

Signatures authenticate metadata claims, not infrastructure truth. Independent attestation can strengthen claims but requires a separate trust model. Opaque domain IDs limit exposure; directory metadata caveats from ADR-0013 still apply.

## MVP scope

Own-device placements can use home/ISP classification in the MVP. Strict placement against external peers becomes relevant when storage sharing or service providers are enabled.

## Open questions

- Canonical wire encoding and signature bytes.
- Who issues opaque domain IDs and prevents Sybil reuse.
- Attestation format and trust anchors.
- Whether placement records synchronize between devices and how stale records are handled.

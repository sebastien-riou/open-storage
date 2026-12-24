# ADR-0022: Failure-domain-aware replica placement

Status: accepted; complete-copy wording amended by ADR-0029

## Context

ADR-0014 and ADR-0018 set replication and checking policy, and docs/11 treats placement independence as a durability parameter. They do not prevent two replicas of a chunk from being placed in the same data center, availability zone, ASN, or other correlated failure domain. Such placement invalidates the independent-peer assumption used by durability scenarios.

## Decision

1. **Failure domains.** A failure domain is a failure unit that can affect multiple peers at once, such as a data center, availability zone, ASN/ISP, or shared power/network dependency. Peers advertise signed failure-domain metadata. Opaque domain IDs may be used instead of exact infrastructure identifiers to limit exposure.
2. **Default placement request.** New placement requests ask for distinct failure domains across all replicas of a chunk, including the user's complete copy and other user-owned devices. If erasure coding is introduced, the same rule applies to fragments. This is a placement policy under ADR-0014, not a change to the ADR-0018 replication factor.
3. **Placement record and repair.** The placement manifest records the failure-domain ID of each replica. Placement and repair check this set, prefer peers outside it, and re-place replicas when a collision or metadata change is detected.
4. **Unknown metadata and downgrade.** Unknown or invalid failure-domain metadata does not count as an independent domain for a strict placement. If the requested policy cannot be satisfied, the app must warn and require explicit user acceptance of a weaker policy or selection of another peer; it must not silently downgrade.
5. **Metadata trust limitation.** Signatures authenticate the peer's claim, not its truth. This prevents accidental or honest same-domain placement but does not stop malicious lies, Sybil identities, or collusion. Stronger guarantees require independent attestation or conservative correlation assumptions in the durability model.

## Consequences

- Peers and directories need a failure-domain metadata schema and signature verification; user-owned devices need a home/ISP failure-domain classification.
- Placement, repair, and the placement manifest need failure-domain fields and collision checks.
- The UI must show the effective failure-domain policy and warn when strict placement cannot be satisfied.
- Durability scenarios must model correlated failures within a domain and provider concentration.
- Discovery metadata caveats in ADR-0013 apply to failure-domain records.

# ADR-0018: Default remote replication factor 4

Status: accepted; phone-only complete-copy clause superseded by ADR-0029

Supersedes: ADR-0014, default replication factor clause only

## Context

Spike S5 evaluated replication and repair under the provisional reference scenarios in docs/11. For a provisional 0.1% annual vault data-loss target, 4 remote replicas plus the user's complete copy cover all modeled scenarios with 7-day repair. The 10 TB scenario at 10% annual peer failure with 30-day repair requires 5 remote replicas. The model assumes independent peers and chunks and exponential repair; it is not a durability guarantee.

ADR-0014 left the replication default provisional pending this review. The checking interval, shard size, and challenge unit remain separate decisions.

## Decision

1. **Default remote replication.** New placements default to 4 remote replicas, in addition to at least one complete user-owned copy required by ADR-0012. When that copy is independent and available, the default therefore has 5 total replicas. This is a planning default, not a protocol constant.
2. **User override.** Users can request higher replication, including 5 remote replicas, and shorter checking intervals under ADR-0014. The app displays the effective policy and resource cost. For large, high-churn, or slow-repair scenarios, the app should recommend reviewing the replication request.
3. **Negotiation and downgrade.** Node limits, placement negotiation, policy changes, and the prohibition on silent downgrade remain as defined in ADR-0014. A weaker policy requires explicit user acceptance or selection of another peer.
4. **Checking and shard parameters.** The randomized 7-day check interval remains provisional. Spike S5's 64 KiB spot-check blocks and 1 GiB shards are planning recommendations only; they are not accepted protocol constants by this ADR.

## Consequences

- Default provider storage and barter accounting increase relative to the previous provisional remote replication factor 3.
- The UI must show effective remote replication, the user-owned complete copy, and checking frequency.
- Policy changes trigger upgrade or repair of existing placements where capacity allows.
- Durability claims remain scenario-based. Correlated failures, actual churn telemetry, and final numerical targets remain open.

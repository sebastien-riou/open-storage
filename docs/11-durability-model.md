# 11 - Durability model and reference scenarios

Status: draft. Phone-only placement and direct peer repair are amended by ADR-0029 and ADR-0030.

## Requirement form

Durability is scenario-based, not a single universal number. A durability claim must state the vault size and peer failure assumptions it depends on.

## Exogenous inputs

- User vault size in bytes.
- Peer failure or churn rate, including correlated failures between peers.

These are inputs to the model, not design decisions.

## Design parameters

- Chunk size and chunk count (ADR-0015).
- Replication factor and checking policy (ADR-0014 and ADR-0018).
- Heartbeat and integrity-check intervals.
- Repair time and repair policy, including direct storage-peer repair under ADR-0030.
- Erasure coding or replication.
- Placement independence between peers, requested as distinct failure domains under ADR-0022.

## Failure-domain placement

ADR-0022 requests distinct failure domains for all replicas of a chunk, including all user-owned replicas. The durability model must consume the placement manifest's domain sets and model correlated failures within each domain. Signed self-declared metadata is best-effort and does not prove independence; strict external placement requires independent attestation under ADR-0023, and unknown or conflicting metadata fails closed for strict placement.

## Reference scenarios for spikes

| Scenario | Vault size | Peer annual failure rate |
|---|---|---|
| Small | 100 GB | 1% |
| Medium | 1 TB | 5% |
| Large | 10 TB | 10% |

These are planning assumptions, not measurements or guarantees. Vault size and peer failure rate should also be varied independently; the table is only a starting point for durability spikes.

## Method

1. Convert vault size to chunk count using the provisional chunk size.
2. Model peer churn, detection, and repair over one year, including correlated failures within each failure domain.
3. Output the probability of any permanent vault data loss for each scenario.
4. Tune the ADR-0014 and ADR-0018 defaults and identify when user-requested higher replication or checking is needed.

## Spike S5 result and default

See [spike S5](../spikes/S5/README.md). The planning model validates against analytical and Monte Carlo checks. Under the provisional 0.1% annual vault-loss target, ADR-0018 sets the default to 4 remote replicas plus the user's complete copy when such a copy exists. This covers all modeled 7-day-repair reference scenarios. The large scenario with 30-day repair requires 5 remote replicas; users can request higher replication or explicitly accept a weaker policy. Phone-only setups without a local complete copy follow ADR-0029 and ADR-0030 and require a separate replication and durability review; this planning result is not carried over to them. This remains a scenario-based planning result, not a durability guarantee.

## Spike S9 result: correlated domains

See [spike S9](../spikes/S9/README.md). Under the planning assumption that domain annual failure probability equals the S5 peer failure probability, distinct-domain placement reproduces the S5 independent-peer results. Paired-domain placement can invalidate the total-5 default at 7-day repair for the 1 TB and 10 TB reference scenarios, and fully colocated replicas lose the chunk on the first domain failure. Vault loss still assumes chunk independence, so these estimates are not a guaranteed bound; [spike S10](../spikes/S10/README.md) isolates cross-chunk correlation without repair. ADR-0018 is unchanged; strict placement under ADR-0022 or explicit user acceptance of a weaker policy remains required.

## Spike S10 result: cross-chunk correlation

See [spike S10](../spikes/S10/README.md). In a no-repair model where each chunk randomly selects distinct domains, shared-domain correlation concentrates chunk losses and can make the independent-chunk formula overestimate annual vault-loss probability. The effect decreases as the number of domains grows. This does not make the independent formula a guaranteed bound: repair, non-random placement, and correlated domain failures still need modeling. ADR-0018 and ADR-0022 are unchanged.

## Spike S11 result: repair with cross-chunk correlation

See [spike S11](../spikes/S11/README.md). In a small-vault event-driven stress model with shared initial domains and per-chunk repair domains, shared domains usually reduced annual vault loss relative to independent chunks. Twenty-six scenarios showed a decrease beyond four standard errors and none showed a significant increase. The largest decrease was 0.2303 at 30-day repair with two replicas and two shared domains. Full-size vaults, low-probability reference scenarios, repair capacity constraints, and shared repair domains remain open. ADR-0018 and ADR-0022 are unchanged.

## Open questions

- Final numerical durability target for each reference scenario; the 0.1% target used by S5 is still provisional.
- Phone-only replication and durability without a local complete copy, including direct service-to-barter repair while the phone is offline (ADR-0029, ADR-0030).
- Actual peer churn telemetry, if available. If unavailable, use conservative planning scenarios.
- Peer correlation and provider concentration, including registry operation, attestation staleness, and residual collusion risk under ADR-0023.
- Analytical full-size vault model for cross-chunk correlated durability with repair (S11).
- Heartbeat, checking, and repair-time assumptions.
- How vault size and chunk count affect manifest and challenge overhead.


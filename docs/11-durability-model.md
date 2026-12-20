# 11 - Durability model and reference scenarios

Status: draft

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
- Repair time and repair policy.
- Erasure coding or replication.
- Placement independence between peers, requested as distinct failure domains under ADR-0022.

## Failure-domain placement

ADR-0022 requests distinct failure domains for all replicas of a chunk, including the user's complete copy. The durability model must consume the placement manifest's domain sets and model correlated failures within each domain. Signed self-declared metadata prevents accidental collisions but does not prove independence; strict durability claims need independent attestation or conservative correlation assumptions.

## Reference scenarios for spikes

| Scenario | Vault size | Peer annual failure rate |
|---|---|---|
| Small | 100 GB | 1% |
| Medium | 1 TB | 5% |
| Large | 10 TB | 10% |

These are planning assumptions, not measurements or guarantees. Vault size and peer failure rate should also be varied independently; the table is only a starting point for spikes S5 and S8.

## Method

1. Convert vault size to chunk count using the provisional chunk size.
2. Model peer churn, detection, and repair over one year, including correlated failures within each failure domain.
3. Output the probability of any permanent vault data loss for each scenario.
4. Tune the ADR-0014 and ADR-0018 defaults and identify when user-requested higher replication or checking is needed.

## Spike S5 result and default

See [spike S5](../spikes/S5/README.md). The planning model validates against analytical and Monte Carlo checks. Under the provisional 0.1% annual vault-loss target, ADR-0018 sets the default to 4 remote replicas plus the user's complete copy. This covers all modeled 7-day-repair reference scenarios. The large scenario with 30-day repair requires 5 remote replicas; users can request higher replication or explicitly accept a weaker policy. This remains a scenario-based planning result, not a durability guarantee.

## Spike S9 result: correlated domains

See [spike S9](../spikes/S9/README.md). Under the planning assumption that domain annual failure probability equals the S5 peer failure probability, distinct-domain placement reproduces the S5 independent-peer results. Paired-domain placement can invalidate the total-5 default at 7-day repair for the 1 TB and 10 TB reference scenarios, and fully colocated replicas lose the chunk on the first domain failure. Vault loss still assumes chunk independence, so these estimates can be optimistic. ADR-0018 is unchanged; strict placement under ADR-0022 or explicit user acceptance of a weaker policy remains required.

## Open questions

- Final numerical durability target for each reference scenario; the 0.1% target used by S5 is still provisional.
- Actual peer churn telemetry, if available. If unavailable, use conservative planning scenarios.
- Peer correlation and provider concentration, including whether self-declared failure-domain metadata needs independent attestation (ADR-0022).
- Heartbeat, checking, and repair-time assumptions.
- How vault size and chunk count affect manifest and challenge overhead.


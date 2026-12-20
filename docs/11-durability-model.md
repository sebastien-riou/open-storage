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
- Placement independence between peers.

## Reference scenarios for spikes

| Scenario | Vault size | Peer annual failure rate |
|---|---|---|
| Small | 100 GB | 1% |
| Medium | 1 TB | 5% |
| Large | 10 TB | 10% |

These are planning assumptions, not measurements or guarantees. Vault size and peer failure rate should also be varied independently; the table is only a starting point for spikes S5 and S8.

## Method

1. Convert vault size to chunk count using the provisional chunk size.
2. Model peer churn, detection, and repair over one year.
3. Output the probability of any permanent vault data loss for each scenario.
4. Tune the ADR-0014 and ADR-0018 defaults and identify when user-requested higher replication or checking is needed.

## Spike S5 result and default

See [spike S5](../spikes/S5/README.md). The planning model validates against analytical and Monte Carlo checks. Under the provisional 0.1% annual vault-loss target, ADR-0018 sets the default to 4 remote replicas plus the user's complete copy. This covers all modeled 7-day-repair reference scenarios. The large scenario with 30-day repair requires 5 remote replicas; users can request higher replication or explicitly accept a weaker policy. This remains a scenario-based planning result, not a durability guarantee.

## Open questions

- Final numerical durability target for each reference scenario; the 0.1% target used by S5 is still provisional.
- Actual peer churn telemetry, if available. If unavailable, use conservative planning scenarios.
- Peer correlation and provider concentration.
- Heartbeat, checking, and repair-time assumptions.
- How vault size and chunk count affect manifest and challenge overhead.


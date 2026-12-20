# Spike S5: durability and integrity-check overhead

Status: completed feasibility study. This is a planning model, not a durability guarantee. ADR-0018 sets the default remote replication factor to 4; the checking and shard parameters remain provisional.

## Questions

- Can the reference scenarios in docs/11 meet a 0.1% annual vault data-loss target?
- What replication factor is needed?
- What challenge block size, shard size, and checking interval are reasonable?

## Model and assumptions

- Continuous-time Markov chain: state k is the number of active replicas. Active replicas fail independently at rate k*lambda. Missing replicas repair at rate (r-k)*mu when k>0. State 0 is absorbing.
- Peer annual failure probabilities: 1%, 5%, and 10%. Repair mean times: 1, 7, and 30 days, exponentially distributed.
- Vault sizes: 100 GB, 1 TB, and 10 TB, decimal units. Chunk size: provisional 4 MiB from ADR-0015.
- Vault loss is estimated as 1 - (1 - p_chunk)^N, assuming chunk independence.
- Own-copy translation: the user's complete copy counts as one additional independent replica. Remote replication is total replicas minus one. This is conservative when the own copy is more reliable than a typical peer.
- Challenge planning assumptions: 256-byte request, 1 KiB response metadata, 32-byte Merkle hashes, 4 KiB or 64 KiB spot-check blocks.

## Validation

- No-repair analytical limit: maximum absolute difference 1.15e-12.
- Monte Carlo validation: 20,000 trials per stress case, seeds 12345 and 12346. Absolute differences were 0.00101 and 0.00096, within four Monte Carlo standard errors.
- Full results: ctmc_results.csv, recommendations.csv, own_copy_translation.csv, analytical_limits.csv, monte_carlo_validation.csv, challenge_overhead.csv, summary.json.

## Durability results

Target: annual vault data-loss probability at most 0.001.

Paired scenarios from docs/11. Total-4 loss means three remote replicas plus the user's complete copy.

| Vault | Peer failure/year | Repair mean | Minimum total replicas | Remote replicas with own copy | Total-4 vault loss |
|---|---:|---:|---:|---:|---:|
| 100 GB | 1% | 1 day | 3 | 2 | 1.99e-11 |
| 100 GB | 1% | 7 days | 3 | 2 | 6.62e-9 |
| 100 GB | 1% | 30 days | 3 | 2 | 4.57e-7 |
| 1 TB | 5% | 1 day | 3 | 2 | 1.35e-7 |
| 1 TB | 5% | 7 days | 4 | 3 | 4.47e-5 |
| 1 TB | 5% | 30 days | 5 | 4 | 0.00306 |
| 10 TB | 10% | 1 day | 4 | 3 | 2.40e-5 |
| 10 TB | 10% | 7 days | 5 | 4 | 0.00790 |
| 10 TB | 10% | 30 days | 6 | 5 | 0.414 |

Full-grid finding: total 5 replicas, meaning remote 4 plus the user's complete copy, is the smallest single choice covering all 7-day-repair scenarios. At 30-day repair, 10 TB at 10% peer failure requires total 6, meaning remote 5 plus the own copy.

Decision: [ADR-0018](../../adr/0018-default-remote-replication-factor-4.md) accepts remote replication factor 4 as the general default, plus the user's complete copy, with user override to 5 for large, high-churn, or slow-repair scenarios. Remote 3 is sufficient only for smaller, lower-churn, or fast-repair cases. The 0.1% target remains provisional, and the challenge and shard parameters below remain planning recommendations.

## Integrity-check overhead

| Block | Shard | Merkle proof | Bandwidth per verified block | Annual GB/TB at 7 days | Annual GB/TB at 1 day |
|---|---|---:|---:|---:|---:|
| 4 KiB | 1 GiB, 256 chunks | 256 B | 1.375x | 0.274 | 1.915 |
| 64 KiB | 256 MiB, 64 chunks | 192 B | 1.022x | 13.016 | 91.113 |
| 64 KiB | 1 GiB, 256 chunks | 256 B | 1.023x | 3.257 | 22.800 |
| 64 KiB | 4 GiB, 1024 chunks | 320 B | 1.024x | 0.815 | 5.705 |

Planning recommendation: use 64 KiB spot-check blocks for bandwidth efficiency per verified data. A 1 GiB shard is a balanced planning unit; 4 GiB shards reduce annual bandwidth but create larger repair units. Seven-day checks are reasonable at these shard sizes. Daily checks multiply challenge bandwidth by about seven, which supports the node-side frequency limits in ADR-0014.

## Limitations

- Independent peers and chunks; correlated failures are not modeled.
- Exponential repair times; fixed repair delays may differ.
- Vault loss assumes chunk independence and can underestimate correlated loss.
- Challenge metadata sizes are planning assumptions.
- The own-copy translation assumes the own copy has no higher failure rate than a typical peer.

## Reproduce

Run analysis.py with Python, NumPy, SciPy, and pandas. The script writes the CSV and JSON results beside itself.


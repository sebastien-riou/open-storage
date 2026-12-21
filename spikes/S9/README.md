# Spike S9: correlated failure domains and placement

Status: completed feasibility study. This is a planning model, not a durability guarantee. ADR-0018 and ADR-0022 are unchanged.

## Question

- How does sharing a failure domain between replicas change annual chunk and vault loss?
- Does total 5 replicas (remote 4 plus the user's complete copy) still meet the provisional 0.1% annual vault-loss target in the docs/11 reference scenarios?
- What placement policy preserves the S5 independence assumption?

## Model and assumptions

- Domain-level CTMC extending S5. A state stores active replica counts per domain. A domain failure removes all active replicas in that domain. Each repair adds one replica in a new healthy singleton domain. The empty state is absorbing.
- Placement modes: distinct_domains (one replica per domain), paired_domains (at most two replicas per domain), and colocated (all replicas in one domain).
- Domain annual failure probability is set equal to the S5 peer annual failure probability for each paired scenario: 1%, 5%, and 10%. This is a planning assumption, not telemetry.
- Repair mean times are 1, 7, and 30 days, exponentially distributed. Total replicas range from 2 to 6. Vault sizes and the provisional 4 MiB chunk size match S5.
- Vault loss uses the S5 chunk-independence formula. It is not a guaranteed bound when chunks share failure domains; [spike S10](../S10/README.md) isolates cross-chunk correlation without repair.

## Validation

- distinct_domains reproduces the S5 independent-replica CTMC with maximum absolute difference 6.51e-19.
- The no-repair analytical limit q^initial_domain_count matches with maximum absolute difference 2.31e-12.
- Monte Carlo validation used 20,000 trials per stress case with seeds 12345, 12346, and 12347. All differences were within four Monte Carlo standard errors.
- Full results are in results/correlated_ctmc.csv, results/recommendations.csv, results/validation.csv, results/monte_carlo_validation.csv, and results/summary.json.

## Seven-day reference results

Target: annual vault data-loss probability at most 0.001. Default total 5 means remote 4 plus the user's complete copy. "None" means no total from 2 through 6 met the target.

| Vault | Domain failure/year | Placement | Minimum total replicas for target | Default total-5 vault loss | Default meets target? |
|---|---:|---|---:|---:|---|
| 100 GB | 1% | distinct domains | 3 | 1.58596e-12 | Yes |
| 100 GB | 1% | paired domains | 5 | 1.07882e-05 | Yes |
| 100 GB | 1% | colocated | None | 1.0 | No |
| 1 TB | 5% | distinct domains | 4 | 5.46896e-08 | Yes |
| 1 TB | 5% | paired domains | None | 1.36772e-02 | No |
| 1 TB | 5% | colocated | None | 1.0 | No |
| 10 TB | 10% | distinct domains | 5 | 1.98906e-05 | Yes |
| 10 TB | 10% | paired domains | None | 0.677900 | No |
| 10 TB | 10% | colocated | None | 1.0 | No |

At 30-day repair, distinct domains reproduce the S5 result that the 10 TB at 10% scenario needs total 6. Paired domains fail more scenarios, and colocated replicas fail every reference scenario.

## Findings and decision affected

- Strict distinct-domain placement preserves the S5 independent-peer durability model when domain and peer annual failure rates are equal. This supports ADR-0022 as the placement policy required to maintain that assumption.
- Paired-domain placement can invalidate the total-5 default at 7-day repair for the 1 TB and 10 TB reference scenarios. Within the modeled total range of 2 through 6, those paired scenarios had no feasible option under the target.
- Fully colocated replicas are not acceptable for durability: the first domain failure loses the chunk, and the S5 vault-loss formula approaches 1 for the reference vault sizes.
- ADR-0018 is unchanged. Strict placement under ADR-0022, or explicit user acceptance of a weaker policy under ADR-0014, remains required. Actual domain-failure telemetry remains open. [Spike S10](../S10/README.md) examines cross-chunk correlation without repair; [spike S11](../S11/README.md) adds a limited repair stress test. Full-size repair and placement dynamics remain open.

## Limitations

- Domain failure rates are planning assumptions, not measurements.
- Repair always creates a new healthy singleton domain; real repair capacity and domain availability may differ.
- Vault loss assumes chunk independence and is not a guaranteed bound under cross-chunk correlation; see [spike S10](../S10/README.md).
- Exponential repair times; fixed repair delays may differ.
- Paired domains are a stress case, not a predicted placement distribution.

## Reproduce

Run analysis.py with Python, NumPy, SciPy, and pandas. The script writes results to results/.

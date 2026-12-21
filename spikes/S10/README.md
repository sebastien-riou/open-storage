# Spike S10: cross-chunk correlated durability without repair

Status: completed limited throwaway model. This is a planning model, not a durability guarantee. ADR-0018 and ADR-0022 are unchanged.

## Question

- How does sharing failure domains across chunks change annual vault-loss probability?
- Is the S5 independent-chunk formula a guaranteed bound when chunk losses are correlated?
- What remains open for a complete durability estimate?

## Model and assumptions

- There are D global failure domains. Each domain fails independently with annual probability q.
- Each chunk independently chooses r distinct domains uniformly at random. Total replicas means remote replicas plus the user's complete copy.
- Conditional on f failed domains, a chunk is lost with hypergeometric probability C(f,r)/C(D,r). For N chunks, conditional vault loss is 1-(1-p_chunk)^N. The model sums over f, which captures correlation through the shared failed-domain set.
- Vault loss means at least one chunk is lost. The model has no repair.
- Vault sizes are 100 GB, 1 TB, and 10 TB using decimal GB and the provisional 4 MiB chunk size. Domain failure rates are 1%, 5%, and 10%. Total replicas range from 2 through 6, and D is 1, 2, 10, or 100 times r.
- Domain failure rates are planning assumptions, not measurements.

## Validation

- The D=r limit reproduces q^r with maximum absolute difference 1.74e-18.
- The independent-chunk formula matches its direct calculation with maximum absolute difference 5.10e-16.
- Three Monte Carlo checks used 20,000 trials each. All differences were within four Monte Carlo standard errors.
- Full results are in results/shared_domain_vault_loss.csv, results/validation.csv, results/monte_carlo_validation.csv, and results/summary.json.

## Reference results

Total replicas is 5. D=r means every chunk uses every domain; D=100r approaches the independent-chunk case. Values are annual vault-loss probabilities without repair.

| Vault | Domain failure/year | D=r | D=10r | D=100r | Independent chunks |
|---|---:|---:|---:|---:|---:|
| 100 GB | 1% | 1.00000e-10 | 2.41678e-08 | 2.38414e-06 | 2.38420e-06 |
| 1 TB | 5% | 3.12500e-07 | 6.36898e-05 | 6.87819e-02 | 7.17980e-02 |
| 10 TB | 10% | 1.00000e-05 | 1.63494e-03 | 9.98067e-01 | 1.00000e+00 |

## Findings and decision affected

- In this no-repair random-assignment model, shared-domain correlation concentrates chunk losses and can make the independent-chunk formula overestimate annual vault-loss probability. The effect is largest when D is small relative to the chunk count.
- As D grows, the shared-domain result approaches the independent-chunk formula.
- Chunk independence is therefore not a guaranteed bound for durability claims. This result does not make colocation safe: repair, non-random placement, and correlated domain failures can change the direction and size of the effect.
- ADR-0018 and ADR-0022 remain unchanged. Strict distinct-domain placement remains required for strict requests, or explicit user acceptance of a weaker policy under ADR-0014.

## Limitations

- No repair is modeled; this is a cross-chunk correlation stress test, not a complete durability model.
- Chunk domain assignments are random and independent across chunks; real placement may be correlated.
- Domain failure rates are planning assumptions, and domains fail independently in this spike.
- Repair capacity constraints and placement dynamics can change the direction and size of the correlation effect; [spike S11](../S11/README.md) examines a limited repair stress case.

## Reproduce

Run analysis.py with Python, NumPy, and pandas. The script writes results to results/.

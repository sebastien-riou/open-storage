# Spike S11: repair with cross-chunk correlated placement

Status: completed limited throwaway model. This is a planning stress test, not a durability guarantee. ADR-0018 and ADR-0022 are unchanged.

## Question

- How do repair dynamics change the cross-chunk correlation effects measured in S10?
- Can shared initial domains increase vault-loss probability relative to independent chunks when repair is included?
- What remains open for a complete durability estimate?

## Model and assumptions

- The vault has N chunks. Each chunk has r total replicas and independently chooses r distinct initial domains from a shared pool of D domains.
- Initial domains fail independently with exponential times. Annual failure probability q is converted to a daily rate using -log(1-q)/365.
- A domain failure removes all active replicas in that domain. Each lost replica is repaired after an exponential delay with the requested mean repair time.
- Each repair creates a new healthy singleton domain unique to that chunk. Repair domains therefore do not create cross-chunk sharing; correlation comes only from the initial domains.
- A chunk is permanently lost when its active replica count reaches zero. Vault loss means at least one chunk is permanently lost within one year.
- The stress grid uses N in {5, 10, 20}, q in {10%, 30%}, repair means in {1, 7, 30} days, r in {2, 3, 4, 5, 6}, and D equal to 1, 2, or 10 times r. Each scenario uses 10,000 Monte Carlo trials.
- The independent-chunk baseline uses the S9 distinct-domain CTMC for one chunk and the S9 vault-loss formula.

## Validation

- Eight validation cases used 20,000 trials each. All were within four Monte Carlo standard errors; maximum absolute difference was 0.00405.
- No-repair shared-domain cases reproduce the S10 exact model.
- Single-chunk repair cases reproduce the S9 domain CTMC.
- Independent-chunk repair cases reproduce the S9 per-chunk CTMC vault formula.
- Three representative scenarios were repeated with 40,000 trials. All differences from the 10,000-trial estimates were within four combined standard errors.
- Full results are in results/scenarios.csv, results/monte_carlo_validation.csv, results/convergence.csv, and results/summary.json.

## Illustrative stress results

N=20 chunks, q=30% annual domain failure, r=2 total replicas. Values are annual vault-loss probabilities. Shared with repair is Monte Carlo; the other columns are analytical.

| Repair mean days | D | Shared with repair (MC) | Independent with repair | Shared without repair |
|---|---:|---:|---:|---:|
| 7 | 2 | 0.0324 +/- 0.0018 | 0.089571 | 0.090000 |
| 7 | 4 | 0.0600 +/- 0.0024 | 0.089571 | 0.341398 |
| 7 | 20 | 0.0871 +/- 0.0028 | 0.089571 | 0.727286 |
| 30 | 2 | 0.0691 +/- 0.0025 | 0.299421 | 0.090000 |
| 30 | 4 | 0.1695 +/- 0.0038 | 0.299421 | 0.341398 |
| 30 | 20 | 0.2847 +/- 0.0045 | 0.299421 | 0.727286 |

The independent no-repair probability for these rows is 0.848355. A 40,000-trial convergence check for the D=2, 30-day case gave 0.075075 +/- 0.001318, consistent with the 10,000-trial estimate.

## Findings and decision affected

- In this model, shared initial domains usually reduce the probability of at least one chunk loss relative to independent chunks because losses concentrate around shared domain events. Twenty-six scenarios showed a decrease beyond four standard errors; no scenario showed a significant increase.
- The largest measured decrease was 0.2303: N=20, q=30%, 30-day repair, r=2, D=2 gave 0.0691 shared versus 0.299421 independent.
- As D grows, the shared-domain result approaches the independent-chunk result. Faster repair lowers probabilities and weakens the correlation effect.
- This does not make colocation safe and does not prove that the independent formula is a bound. Repair capacity constraints, shared repair domains, domain availability during repair, and non-random placement could change the result.
- High-replication and low-probability scenarios often produced zero Monte Carlo losses in 10,000 trials. They are not precise estimates, and the docs/11 reference scenarios are not evaluated by this grid.
- ADR-0018 and ADR-0022 remain unchanged. This limited stress test does not justify revising the replication default.

## Limitations

- Small chunk counts and elevated failure rates are used to make Monte Carlo estimation measurable; full-size vaults are not simulated.
- Domain failure rates are planning stress assumptions, not measurements.
- Initial domain failures and repair times are exponential.
- Repair domains are unique to each chunk, so only initial domains create cross-chunk correlation.
- Repair capacity constraints and non-random placement are not modeled.
- Low-probability docs/11 reference scenarios require an analytical or importance-sampling extension.

## Reproduce

Run analysis.py with Python, NumPy, pandas, and SciPy. The script writes results to results/.

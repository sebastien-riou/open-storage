from pathlib import Path
from collections import Counter, deque
import heapq
import json
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

WORK = Path(__file__).resolve().parent
RESULTS = WORK / 'results'
RESULTS.mkdir(parents=True, exist_ok=True)

DAYS = 365.0
TARGET_ANNUAL_VAULT_LOSS = 0.001


def independent_chunk_loss_ctmc(peer_failure_annual, replication_factor, repair_mean_days, days=DAYS):
    """S5 baseline: independent replicas, exponential repair, state 0 absorbing."""
    if peer_failure_annual <= 0:
        return 0.0
    lam = -math.log(1.0 - peer_failure_annual) / days
    mu = 1.0 / repair_mean_days
    r = replication_factor
    Q = np.zeros((r + 1, r + 1), dtype=float)
    for k in range(1, r + 1):
        Q[k, k - 1] += k * lam
        if k < r:
            Q[k, k + 1] += (r - k) * mu
    for k in range(1, r + 1):
        Q[k, k] = -Q[k].sum()
    P = expm(Q * days)
    return float(P[r, 0])


def domain_chunk_loss_ctmc(initial_grouping, total_replicas, domain_failure_annual, repair_mean_days, days=DAYS):
    """S9 CTMC over active domain sizes for one chunk."""
    initial = tuple(sorted(initial_grouping, reverse=True))
    if sum(initial) != total_replicas:
        raise ValueError('Grouping must contain exactly total_replicas replicas')
    if domain_failure_annual <= 0:
        return 0.0
    lam = -math.log(1.0 - domain_failure_annual) / days
    mu = 1.0 / repair_mean_days

    states = [()]
    index = {(): 0}
    queue = deque()

    def add_state(state):
        if state not in index:
            index[state] = len(states)
            states.append(state)
            queue.append(state)

    add_state(initial)
    while queue:
        state = queue.popleft()
        k = sum(state)
        for c in set(state):
            remaining = list(state)
            remaining.remove(c)
            add_state(tuple(sorted(remaining, reverse=True)))
        if k < total_replicas:
            add_state(tuple(sorted(state + (1,), reverse=True)))

    Q = np.zeros((len(states), len(states)), dtype=float)
    for i, state in enumerate(states):
        if not state:
            continue
        k = sum(state)
        counts = Counter(state)
        for c, multiplicity in counts.items():
            remaining = list(state)
            remaining.remove(c)
            new_state = tuple(sorted(remaining, reverse=True))
            Q[i, index[new_state]] += multiplicity * lam
        if k < total_replicas:
            new_state = tuple(sorted(state + (1,), reverse=True))
            Q[i, index[new_state]] += (total_replicas - k) * mu
        Q[i, i] = -Q[i].sum()

    P = expm(Q * days)
    return float(P[index[initial], 0])


def vault_loss(chunk_loss, chunk_count):
    if chunk_loss <= 0:
        return 0.0
    if chunk_loss >= 1:
        return 1.0
    return float(-np.expm1(chunk_count * np.log1p(-chunk_loss)))


def log_binomial(n, k):
    if k < 0 or k > n:
        return -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def shared_domain_vault_loss(q, r, domain_count, n):
    """S10 exact no-repair shared-domain vault loss."""
    if domain_count < r:
        raise ValueError('domain_count must be at least r')
    total = 0.0
    log_denominator = log_binomial(domain_count, r)
    for f in range(domain_count + 1):
        log_p_f = log_binomial(domain_count, f) + f * math.log(q) + (domain_count - f) * math.log1p(-q)
        p_f = math.exp(log_p_f)
        if f < r:
            continue
        p_chunk = math.exp(log_binomial(f, r) - log_denominator)
        if p_chunk >= 1.0:
            p_vault = 1.0
        elif p_chunk <= 0.0:
            p_vault = 0.0
        else:
            p_vault = float(-np.expm1(n * math.log1p(-p_chunk)))
        total += p_f * p_vault
    return min(1.0, max(0.0, total))


def simulate_vault_trial(rng, n_chunks, total_replicas, domain_count, domain_failure_annual, repair_mean_days, placement_mode='shared'):
    """Simulate one vault year and return True if any chunk is permanently lost.

    Initial domains are shared according to placement_mode. Repair always creates
    a new singleton domain unique to the chunk, so repair domains do not create
    cross-chunk sharing. repair_mean_days=None disables repair.
    """
    q = domain_failure_annual
    if q <= 0:
        return False
    lam = -math.log(1.0 - q) / DAYS
    r = total_replicas
    n = n_chunks

    if placement_mode == 'shared':
        if domain_count < r:
            raise ValueError('domain_count must be at least total_replicas')
        domains = list(range(domain_count))
        domain_chunks = {d: [] for d in domains}
        chunk_domains = [set() for _ in range(n)]
        for c in range(n):
            chosen = rng.choice(domain_count, size=r, replace=False)
            for d in chosen:
                d = int(d)
                domain_chunks[d].append(c)
                chunk_domains[c].add(d)
        next_domain = domain_count
    elif placement_mode == 'independent':
        domain_count = n * r
        domain_chunks = {d: [] for d in range(domain_count)}
        chunk_domains = [set() for _ in range(n)]
        for c in range(n):
            for d in range(c * r, (c + 1) * r):
                domain_chunks[d].append(c)
                chunk_domains[c].add(d)
        next_domain = domain_count
    else:
        raise ValueError(placement_mode)

    events = []
    for d in range(domain_count):
        failure_t = float(rng.exponential(1.0 / lam))
        if failure_t <= DAYS:
            heapq.heappush(events, (failure_t, 0, d))

    while events:
        t, kind, payload = heapq.heappop(events)
        if t > DAYS:
            break
        if kind == 0:  # domain failure
            d = payload
            chunks = domain_chunks.pop(d, None)
            if not chunks:
                continue
            for c in chunks:
                chunk_domains[c].discard(d)
                if not chunk_domains[c]:
                    return True
                if repair_mean_days is not None:
                    repair_t = t + float(rng.exponential(repair_mean_days))
                    if repair_t <= DAYS:
                        heapq.heappush(events, (repair_t, 1, c))
        else:  # repair completion
            c = payload
            if not chunk_domains[c] or len(chunk_domains[c]) >= r:
                continue
            d = next_domain
            next_domain += 1
            domain_chunks[d] = [c]
            chunk_domains[c].add(d)
            failure_t = t + float(rng.exponential(1.0 / lam))
            if failure_t <= DAYS:
                heapq.heappush(events, (failure_t, 0, d))
    return False


def monte_carlo_vault_loss(n_chunks, total_replicas, domain_count, domain_failure_annual, repair_mean_days, trials, seed, placement_mode='shared'):
    rng = np.random.default_rng(seed)
    losses = 0
    for _ in range(trials):
        if simulate_vault_trial(rng, n_chunks, total_replicas, domain_count, domain_failure_annual, repair_mean_days, placement_mode):
            losses += 1
    p = losses / trials
    se = math.sqrt(p * (1.0 - p) / trials) if trials else 0.0
    return {'probability': p, 'standard_error': se, 'losses': losses, 'trials': trials}


# Validation against S10: no repair, shared initial domains.
mc_rows = []
validation_cases = [
    # kind, n, r, D, q, repair_days, placement_mode, reference
    ('no_repair_shared_matches_S10', 10, 2, 5, 0.3, None, 'shared', shared_domain_vault_loss(0.3, 2, 5, 10)),
    ('no_repair_shared_matches_S10', 8, 3, 6, 0.3, None, 'shared', shared_domain_vault_loss(0.3, 3, 6, 8)),
    ('no_repair_shared_matches_S10', 5, 2, 2, 0.5, None, 'shared', shared_domain_vault_loss(0.5, 2, 2, 5)),
    # Single chunk with distinct initial domains must match the S9 CTMC.
    ('single_chunk_matches_S9', 1, 3, 3, 0.5, 30.0, 'shared', domain_chunk_loss_ctmc((1, 1, 1), 3, 0.5, 30.0)),
    ('single_chunk_matches_S9', 1, 4, 4, 0.5, 30.0, 'shared', domain_chunk_loss_ctmc((1, 1, 1, 1), 4, 0.5, 30.0)),
    ('single_chunk_matches_S9', 1, 2, 2, 0.3, 7.0, 'shared', domain_chunk_loss_ctmc((1, 1), 2, 0.3, 7.0)),
    # Independent chunks with repair must match the S9 per-chunk CTMC vault formula.
    ('independent_chunks_match_S9', 5, 3, None, 0.3, 30.0, 'independent', vault_loss(domain_chunk_loss_ctmc((1, 1, 1), 3, 0.3, 30.0), 5)),
    ('independent_chunks_match_S9', 10, 2, None, 0.5, 7.0, 'independent', vault_loss(domain_chunk_loss_ctmc((1, 1), 2, 0.5, 7.0), 10)),
]
for i, (kind, n, r, D, q, repair_days, mode, reference) in enumerate(validation_cases):
    mc = monte_carlo_vault_loss(n, r, D, q, repair_days, trials=20000, seed=77000 + i, placement_mode=mode)
    mc_rows.append({
        'check': kind,
        'chunk_count': n,
        'total_replicas': r,
        'domain_count': D if D is not None else n * r,
        'domain_failure_annual': q,
        'repair_mean_days': repair_days if repair_days is not None else 'none',
        'placement_mode': mode,
        'reference_probability': reference,
        'monte_carlo_probability': mc['probability'],
        'monte_carlo_standard_error': mc['standard_error'],
        'monte_carlo_losses': mc['losses'],
        'monte_carlo_trials': mc['trials'],
        'absolute_difference': abs(reference - mc['probability']),
    })
mc_df = pd.DataFrame(mc_rows)
mc_df.to_csv(RESULTS / 'monte_carlo_validation.csv', index=False)
for row in mc_rows:
    assert row['absolute_difference'] <= 4 * row['monte_carlo_standard_error'] + 1e-12, row

print('Validation cases:', len(mc_rows))
print(mc_df.to_string(index=False))

# Stress grid: small vaults and elevated domain failure rates make Monte Carlo
# estimates measurable. These are not the low-probability docs/11 reference cases.
N_CHUNKS = [5, 10, 20]
DOMAIN_FAILURE_ANNUAL = [0.10, 0.30]
REPAIR_MEAN_DAYS = [1.0, 7.0, 30.0]
TOTAL_REPLICAS = [2, 3, 4, 5, 6]
DOMAIN_MULTIPLIERS = [1, 2, 10]
TRIALS = 10000

# Cache the S9 independent-chunk CTMC by failure/repair/replica combination.
independent_chunk_cache = {}
for q in DOMAIN_FAILURE_ANNUAL:
    for repair_days in REPAIR_MEAN_DAYS:
        for r in TOTAL_REPLICAS:
            independent_chunk_cache[(q, repair_days, r)] = domain_chunk_loss_ctmc((1,) * r, r, q, repair_days)

scenario_rows = []
scenario_index = 0
for n in N_CHUNKS:
    for q in DOMAIN_FAILURE_ANNUAL:
        for repair_days in REPAIR_MEAN_DAYS:
            for r in TOTAL_REPLICAS:
                independent_chunk_loss = independent_chunk_cache[(q, repair_days, r)]
                independent_with_repair = vault_loss(independent_chunk_loss, n)
                no_repair_independent = vault_loss(q ** r, n)
                for multiplier in DOMAIN_MULTIPLIERS:
                    domain_count = multiplier * r
                    seed = 100000 + scenario_index
                    mc = monte_carlo_vault_loss(
                        n, r, domain_count, q, repair_days,
                        trials=TRIALS, seed=seed, placement_mode='shared'
                    )
                    no_repair_shared = shared_domain_vault_loss(q, r, domain_count, n)
                    scenario_rows.append({
                        'chunk_count': n,
                        'domain_failure_annual': q,
                        'repair_mean_days': repair_days,
                        'total_replicas': r,
                        'domain_count': domain_count,
                        'domain_multiplier': multiplier,
                        'seed': seed,
                        'shared_vault_loss_probability': mc['probability'],
                        'monte_carlo_standard_error': mc['standard_error'],
                        'monte_carlo_losses': mc['losses'],
                        'monte_carlo_trials': mc['trials'],
                        'independent_vault_loss_with_repair': independent_with_repair,
                        'no_repair_shared_vault_loss_exact': no_repair_shared,
                        'no_repair_independent_vault_loss_exact': no_repair_independent,
                        'shared_minus_independent_with_repair': mc['probability'] - independent_with_repair,
                    })
                    scenario_index += 1

scenarios = pd.DataFrame(scenario_rows)
scenarios.to_csv(RESULTS / 'scenarios.csv', index=False)

# Convergence checks: repeat representative scenarios with four times as many trials.
convergence_cases = [
    (20, 2, 2, 0.30, 30.0),
    (20, 2, 20, 0.30, 30.0),
    (20, 3, 30, 0.30, 7.0),
]
convergence_rows = []
for i, (n, r, domain_count, q, repair_days) in enumerate(convergence_cases):
    base = scenarios[
        (scenarios.chunk_count == n)
        & (scenarios.total_replicas == r)
        & (scenarios.domain_count == domain_count)
        & (scenarios.domain_failure_annual == q)
        & (scenarios.repair_mean_days == repair_days)
    ].iloc[0]
    mc = monte_carlo_vault_loss(
        n, r, domain_count, q, repair_days,
        trials=40000, seed=200000 + i, placement_mode='shared'
    )
    combined_se = math.sqrt(base.monte_carlo_standard_error ** 2 + mc['standard_error'] ** 2)
    difference = abs(base.shared_vault_loss_probability - mc['probability'])
    convergence_rows.append({
        'chunk_count': n,
        'total_replicas': r,
        'domain_count': domain_count,
        'domain_failure_annual': q,
        'repair_mean_days': repair_days,
        'initial_probability_10k': base.shared_vault_loss_probability,
        'initial_standard_error_10k': base.monte_carlo_standard_error,
        'convergence_probability_40k': mc['probability'],
        'convergence_standard_error_40k': mc['standard_error'],
        'convergence_losses': mc['losses'],
        'convergence_trials': mc['trials'],
        'absolute_difference': difference,
        'combined_standard_error': combined_se,
    })
convergence = pd.DataFrame(convergence_rows)
convergence.to_csv(RESULTS / 'convergence.csv', index=False)
for row in convergence_rows:
    assert row['absolute_difference'] <= 4 * row['combined_standard_error'] + 1e-12, row

summary = {
    'model': 'Event-driven vault Monte Carlo. Initial domains are shared across chunks; each chunk chooses r distinct initial domains. Domain failures remove all active replicas in the domain. Repair creates a new singleton domain unique to the chunk. Vault loss is at least one permanently lost chunk within one year.',
    'assumptions': {
        'chunk_counts': N_CHUNKS,
        'domain_failure_annual': DOMAIN_FAILURE_ANNUAL,
        'repair_mean_days': REPAIR_MEAN_DAYS,
        'total_replicas': TOTAL_REPLICAS,
        'domain_multipliers': DOMAIN_MULTIPLIERS,
        'monte_carlo_trials_per_scenario': TRIALS,
        'placement': 'Strict distinct initial domains; shared global domain pool.',
        'repair_placement': 'Each repaired replica is placed in a new healthy singleton domain unique to the chunk.',
        'scope': 'Limited stress test combining S9 repair dynamics with S10 cross-chunk correlation.',
    },
    'limitations': [
        'Small chunk counts (5, 10, and 20) are used because elevated failure rates make Monte Carlo estimation measurable; full-size vaults are not simulated.',
        'Domain failure rates are planning stress assumptions, not measurements.',
        'Initial domains fail independently with exponential times; repair times are exponential.',
        'Repair domains are unique to each chunk, so cross-chunk correlation comes only from initial domains.',
        'Repair capacity constraints, domain availability during repair, and non-random placement are not modeled.',
        'Low-probability docs/11 reference scenarios are not estimated by this Monte Carlo grid.',
    ],
    'findings': {
        'scenarios_with_shared_below_independent_beyond_four_standard_errors': int(((scenarios.monte_carlo_standard_error > 0) & (scenarios.shared_minus_independent_with_repair < -4 * scenarios.monte_carlo_standard_error)).sum()),
        'scenarios_with_shared_above_independent_beyond_four_standard_errors': int(((scenarios.monte_carlo_standard_error > 0) & (scenarios.shared_minus_independent_with_repair > 4 * scenarios.monte_carlo_standard_error)).sum()),
        'largest_shared_below_independent_difference': float(scenarios.shared_minus_independent_with_repair.min()),
    },
    'validation': {
        'cases': mc_rows,
        'max_absolute_difference': float(mc_df.absolute_difference.max()),
        'all_within_four_standard_errors': True,
        'convergence_cases': convergence_rows,
        'all_convergence_checks_within_four_combined_standard_errors': True,
    },
}
(RESULTS / 'summary.json').write_text(json.dumps(summary, indent=2))

print('\nScenario rows:', len(scenarios))
print('Maximum absolute shared-minus-independent difference:', scenarios.shared_minus_independent_with_repair.abs().max())
print('Cases where shared with repair exceeds independent with repair:', int((scenarios.shared_minus_independent_with_repair > 0).sum()))
print('\nLargest positive shared-minus-independent cases:')
print(scenarios.nlargest(10, 'shared_minus_independent_with_repair')[[
    'chunk_count', 'domain_failure_annual', 'repair_mean_days', 'total_replicas',
    'domain_count', 'shared_vault_loss_probability', 'independent_vault_loss_with_repair',
    'shared_minus_independent_with_repair'
]].to_string(index=False))

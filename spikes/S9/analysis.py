from pathlib import Path
from collections import Counter, deque
import heapq
import json
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

WORK = Path(__file__).resolve().parent
WORK.mkdir(parents=True, exist_ok=True)
RESULTS = WORK / 'results'
RESULTS.mkdir(parents=True, exist_ok=True)

DAYS = 365.0
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB, provisional ADR-0015
VAULT_SIZES_GB = [100, 1000, 10000]  # decimal GB
PEER_FAILURE_ANNUAL = [0.01, 0.05, 0.10]
REPAIR_MEAN_DAYS = [1, 7, 30]
TOTAL_REPLICAS = [2, 3, 4, 5, 6]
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


def placement_grouping(mode, r):
    if mode == 'distinct_domains':
        return tuple([1] * r)
    if mode == 'paired_domains':
        return tuple([2] * (r // 2) + ([1] if r % 2 else []))
    if mode == 'colocated':
        return tuple([r])
    raise ValueError(mode)


def domain_chunk_loss_ctmc(initial_grouping, total_replicas, domain_failure_annual, repair_mean_days, days=DAYS):
    """CTMC over active domain sizes.

    A state is a sorted tuple of active replica counts per domain. A domain
    failure removes all active replicas in that domain. Each repair adds one
    replica in a new healthy singleton domain. The empty state is absorbing.
    """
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


def chunk_count(vault_gb):
    return int(math.ceil(vault_gb * 1e9 / CHUNK_SIZE))


# Full grid. Chunk loss is computed once per failure/repair/replica/grouping
# combination and reused across vault sizes.
chunk_rows = []
for q in PEER_FAILURE_ANNUAL:
    for repair_days in REPAIR_MEAN_DAYS:
        for r in TOTAL_REPLICAS:
            for mode in ['distinct_domains', 'paired_domains', 'colocated']:
                grouping = placement_grouping(mode, r)
                p_chunk = domain_chunk_loss_ctmc(grouping, r, q, repair_days)
                chunk_rows.append({
                    'domain_failure_annual': q,
                    'repair_mean_days': repair_days,
                    'total_replicas': r,
                    'placement_mode': mode,
                    'initial_grouping': '-'.join(map(str, grouping)),
                    'initial_domain_count': len(grouping),
                    'chunk_loss_probability': p_chunk,
                })
chunks = pd.DataFrame(chunk_rows)

rows = []
for vault_gb in VAULT_SIZES_GB:
    n = chunk_count(vault_gb)
    for row in chunk_rows:
        rows.append({
            'vault_gb': vault_gb,
            'chunk_count': n,
            **row,
            'remote_replicas_with_own_copy': row['total_replicas'] - 1,
            'vault_loss_probability': vault_loss(row['chunk_loss_probability'], n),
        })
results = pd.DataFrame(rows)
results.to_csv(RESULTS / 'correlated_ctmc.csv', index=False)

recommendation_rows = []
for vault_gb in VAULT_SIZES_GB:
    for q in PEER_FAILURE_ANNUAL:
        for repair_days in REPAIR_MEAN_DAYS:
            for mode in ['distinct_domains', 'paired_domains', 'colocated']:
                subset = results[
                    (results.vault_gb == vault_gb)
                    & (results.domain_failure_annual == q)
                    & (results.repair_mean_days == repair_days)
                    & (results.placement_mode == mode)
                ]
                feasible = subset[subset.vault_loss_probability <= TARGET_ANNUAL_VAULT_LOSS]
                min_total = int(feasible.total_replicas.min()) if not feasible.empty else None
                default = subset[subset.total_replicas == 5].iloc[0]
                recommendation_rows.append({
                    'vault_gb': vault_gb,
                    'domain_failure_annual': q,
                    'repair_mean_days': repair_days,
                    'placement_mode': mode,
                    'min_total_replicas_for_target': min_total,
                    'min_remote_replicas_with_own_copy': max(0, min_total - 1) if min_total is not None else None,
                    'default_total5_vault_loss_probability': default.vault_loss_probability,
                    'default_total5_meets_target': bool(default.vault_loss_probability <= TARGET_ANNUAL_VAULT_LOSS),
                    'target_annual_vault_loss': TARGET_ANNUAL_VAULT_LOSS,
                })
recommendations = pd.DataFrame(recommendation_rows)
recommendations.to_csv(RESULTS / 'recommendations.csv', index=False)

# Validation 1: distinct domains must reproduce the S5 independent-replica CTMC.
validation_rows = []
for q in PEER_FAILURE_ANNUAL:
    for repair_days in REPAIR_MEAN_DAYS:
        for r in TOTAL_REPLICAS:
            baseline = independent_chunk_loss_ctmc(q, r, repair_days)
            distinct = domain_chunk_loss_ctmc(placement_grouping('distinct_domains', r), r, q, repair_days)
            validation_rows.append({
                'check': 'distinct_domains_matches_S5',
                'domain_failure_annual': q,
                'repair_mean_days': repair_days,
                'total_replicas': r,
                'ctmc_probability': distinct,
                'reference_probability': baseline,
                'absolute_difference': abs(distinct - baseline),
            })
validation = pd.DataFrame(validation_rows)
assert (validation.absolute_difference < 1e-10).all(), validation

# Validation 2: with no repair, all initial domains must fail before chunk loss.
# Independent domain failures give q ** initial_domain_count.
limit_rows = []
for q in PEER_FAILURE_ANNUAL:
    for r in [2, 3, 4, 5]:
        for mode in ['distinct_domains', 'paired_domains', 'colocated']:
            grouping = placement_grouping(mode, r)
            numeric = domain_chunk_loss_ctmc(grouping, r, q, repair_mean_days=1e12)
            analytical = q ** len(grouping)
            limit_rows.append({
                'check': 'no_repair_analytical_limit',
                'domain_failure_annual': q,
                'total_replicas': r,
                'placement_mode': mode,
                'initial_domain_count': len(grouping),
                'ctmc_probability': numeric,
                'analytical_probability': analytical,
                'absolute_difference': abs(numeric - analytical),
            })
limits = pd.DataFrame(limit_rows)
assert (limits.absolute_difference < 1e-10).all(), limits
validation = pd.concat([validation, limits], ignore_index=True)
validation.to_csv(RESULTS / 'validation.csv', index=False)


# Event-driven Monte Carlo validation for correlated placement.
def monte_carlo_domain_loss(initial_grouping, total_replicas, domain_failure_annual, repair_mean_days, trials, seed, days=DAYS):
    rng = np.random.default_rng(seed)
    lam = -math.log(1.0 - domain_failure_annual) / days
    lost = 0
    for _ in range(trials):
        events = []
        active_domains = {}
        next_domain_id = 0

        def add_domain(count, current_t):
            nonlocal next_domain_id
            domain_id = next_domain_id
            next_domain_id += 1
            active_domains[domain_id] = count
            failure_t = current_t + float(rng.exponential(1.0 / lam))
            if failure_t <= days:
                heapq.heappush(events, (failure_t, 0, domain_id))

        for count in initial_grouping:
            add_domain(count, 0.0)
        active = sum(initial_grouping)
        is_lost = False
        while events:
            t, kind, payload = heapq.heappop(events)
            if t > days or is_lost:
                break
            if kind == 0:  # domain failure
                domain_id = payload
                if domain_id not in active_domains:
                    continue
                count = active_domains.pop(domain_id)
                active -= count
                if active == 0:
                    is_lost = True
                    break
                for _ in range(count):
                    repair_t = t + float(rng.exponential(repair_mean_days))
                    heapq.heappush(events, (repair_t, 1, 0))
            else:  # repair adds a new singleton domain
                if active >= total_replicas:
                    continue
                add_domain(1, t)
                active += 1
        if is_lost:
            lost += 1
    p = lost / trials
    se = math.sqrt(p * (1 - p) / trials) if trials else 0.0
    return {'probability': p, 'standard_error': se, 'losses': lost, 'trials': trials}


mc_rows = []
stress_cases = [
    ((2, 1), 3, 0.5, 30),
    ((2, 2), 4, 0.5, 365),
    ((4,), 4, 0.5, 30),
]
for i, (grouping, r, q, repair_days) in enumerate(stress_cases):
    exact = domain_chunk_loss_ctmc(grouping, r, q, repair_days)
    mc = monte_carlo_domain_loss(grouping, r, q, repair_days, trials=20000, seed=12345 + i)
    mc_rows.append({
        'initial_grouping': '-'.join(map(str, grouping)),
        'total_replicas': r,
        'domain_failure_annual': q,
        'repair_mean_days': repair_days,
        'ctmc_probability': exact,
        'monte_carlo_probability': mc['probability'],
        'monte_carlo_standard_error': mc['standard_error'],
        'monte_carlo_losses': mc['losses'],
        'monte_carlo_trials': mc['trials'],
        'absolute_difference': abs(exact - mc['probability']),
    })
mc_df = pd.DataFrame(mc_rows)
mc_df.to_csv(RESULTS / 'monte_carlo_validation.csv', index=False)
for row in mc_rows:
    assert row['absolute_difference'] <= 4 * row['monte_carlo_standard_error'] + 1e-12, row

summary = {
    'model': 'Domain-level CTMC. A state stores active replica counts per domain; domain failure removes all replicas in that domain; each repair adds a new singleton domain.',
    'assumptions': {
        'chunk_size_mib': CHUNK_SIZE / (1024 * 1024),
        'vault_sizes_gb_decimal': VAULT_SIZES_GB,
        'domain_failure_annual': PEER_FAILURE_ANNUAL,
        'repair_mean_days': REPAIR_MEAN_DAYS,
        'total_replicas': TOTAL_REPLICAS,
        'placement_modes': ['distinct_domains', 'paired_domains', 'colocated'],
        'target_annual_vault_loss': TARGET_ANNUAL_VAULT_LOSS,
        'domain_failure_rate_assumption': 'Domain annual failure probability is set equal to the S5 peer annual failure probability for each paired scenario.',
        'repair_placement': 'Each repaired replica is placed in a new healthy singleton domain.',
    },
    'limitations': [
        'Vault loss still assumes chunk independence and can underestimate correlated loss across chunks.',
        'Domain failure rates are planning assumptions, not measurements.',
        'Repair always creates a new healthy singleton domain; real repair capacity and domain availability may differ.',
        'Exponential repair times; fixed repair delays may differ.',
    ],
    'validation': {
        'distinct_domains_matches_S5_max_absolute_difference': float(validation[validation.check == 'distinct_domains_matches_S5'].absolute_difference.max()),
        'no_repair_analytical_limit_max_absolute_difference': float(limits.absolute_difference.max()),
        'monte_carlo': mc_rows,
    },
}
(RESULTS / 'summary.json').write_text(json.dumps(summary, indent=2))

print('CTMC rows:', len(results))
print('Validation max differences:', summary['validation']['distinct_domains_matches_S5_max_absolute_difference'], summary['validation']['no_repair_analytical_limit_max_absolute_difference'])
print('\nMonte Carlo validation:')
print(mc_df.to_string(index=False))
print('\nSeven-day repair, total 5 replicas (remote 4 plus own copy):')
print(recommendations[(recommendations.repair_mean_days == 7) & (recommendations.vault_gb.isin([100, 1000, 10000]))][[
    'vault_gb', 'domain_failure_annual', 'placement_mode', 'min_total_replicas_for_target',
    'default_total5_vault_loss_probability', 'default_total5_meets_target'
]].to_string(index=False))

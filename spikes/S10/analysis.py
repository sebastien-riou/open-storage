from pathlib import Path
import json
import math

import numpy as np
import pandas as pd

WORK = Path(__file__).resolve().parent
WORK.mkdir(parents=True, exist_ok=True)
RESULTS = WORK / 'results'
RESULTS.mkdir(parents=True, exist_ok=True)

DAYS = 365.0
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB, provisional ADR-0015
VAULT_SIZES_GB = [100, 1000, 10000]  # decimal GB
DOMAIN_FAILURE_ANNUAL = [0.01, 0.05, 0.10]
TOTAL_REPLICAS = [2, 3, 4, 5, 6]
DOMAIN_MULTIPLIERS = [1, 2, 10, 100]  # D = multiplier * r
TARGET_ANNUAL_VAULT_LOSS = 0.001


def chunk_count(vault_gb):
    return int(math.ceil(vault_gb * 1e9 / CHUNK_SIZE))


def log_binomial(n, k):
    if k < 0 or k > n:
        return -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def independent_chunk_vault_loss(q, r, n):
    p_chunk = q ** r
    if p_chunk <= 0:
        return 0.0
    return float(-np.expm1(n * math.log1p(-p_chunk)))


def shared_domain_vault_loss(q, r, domain_count, n):
    """Exact vault loss for random chunk domain assignments.

    There are D global domains. Each chunk independently chooses r distinct
    domains uniformly. Each domain fails independently with probability q.
    Conditional on f failed domains, a random chunk is lost with probability
    C(f,r)/C(D,r), and vault loss conditional on f is computed from N
    independent chunk assignments. Summing over f captures cross-chunk
    correlation through the shared failed-domain set.
    """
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


rows = []
for vault_gb in VAULT_SIZES_GB:
    n = chunk_count(vault_gb)
    for q in DOMAIN_FAILURE_ANNUAL:
        for r in TOTAL_REPLICAS:
            independent = independent_chunk_vault_loss(q, r, n)
            for multiplier in DOMAIN_MULTIPLIERS:
                domain_count = multiplier * r
                shared = shared_domain_vault_loss(q, r, domain_count, n)
                rows.append({
                    'vault_gb': vault_gb,
                    'chunk_count': n,
                    'domain_failure_annual': q,
                    'total_replicas': r,
                    'domain_count': domain_count,
                    'domain_multiplier': multiplier,
                    'shared_domain_vault_loss_probability': shared,
                    'independent_chunk_vault_loss_probability': independent,
                    'absolute_difference': abs(shared - independent),
                    'ratio_shared_over_independent': shared / independent if independent > 0 else None,
                })
results = pd.DataFrame(rows)
results.to_csv(RESULTS / 'shared_domain_vault_loss.csv', index=False)

# Validation 1: D=r means every chunk uses every domain. Vault loss is exactly
# the probability that all r domains fail, q**r.
limit_rows = []
for q in DOMAIN_FAILURE_ANNUAL:
    for r in TOTAL_REPLICAS:
        n = chunk_count(1000)
        numeric = shared_domain_vault_loss(q, r, r, n)
        analytical = q ** r
        limit_rows.append({
            'check': 'all_chunks_share_all_domains',
            'domain_failure_annual': q,
            'total_replicas': r,
            'domain_count': r,
            'ctmc_probability': numeric,
            'analytical_probability': analytical,
            'absolute_difference': abs(numeric - analytical),
        })
limits = pd.DataFrame(limit_rows)
assert (limits.absolute_difference < 1e-12).all(), limits

# Validation 2: independent chunk formula reduces to q**r per chunk and matches
# the direct calculation for a small vault.
independent_rows = []
for q in DOMAIN_FAILURE_ANNUAL:
    for r in TOTAL_REPLICAS:
        n = 10
        numeric = independent_chunk_vault_loss(q, r, n)
        analytical = 1.0 - (1.0 - q ** r) ** n
        independent_rows.append({
            'check': 'independent_chunk_formula',
            'domain_failure_annual': q,
            'total_replicas': r,
            'chunk_count': n,
            'formula_probability': numeric,
            'direct_probability': analytical,
            'absolute_difference': abs(numeric - analytical),
        })
independent_validation = pd.DataFrame(independent_rows)
assert (independent_validation.absolute_difference < 1e-15).all(), independent_validation


# Monte Carlo validation of the shared-domain analytical model on a small case.
def monte_carlo_shared_vault_loss(q, r, domain_count, n, trials, seed):
    rng = np.random.default_rng(seed)
    lost_vaults = 0
    for _ in range(trials):
        failed_domains = set(np.flatnonzero(rng.random(domain_count) < q).tolist())
        vault_lost = False
        for _ in range(n):
            chunk_domains = set(rng.choice(domain_count, size=r, replace=False).tolist())
            if chunk_domains.issubset(failed_domains):
                vault_lost = True
                break
        if vault_lost:
            lost_vaults += 1
    p = lost_vaults / trials
    se = math.sqrt(p * (1 - p) / trials) if trials else 0.0
    return {'probability': p, 'standard_error': se, 'losses': lost_vaults, 'trials': trials}


mc_rows = []
stress_cases = [
    (0.3, 2, 5, 10),
    (0.3, 3, 6, 8),
    (0.5, 2, 2, 5),
]
for i, (q, r, domain_count, n) in enumerate(stress_cases):
    exact = shared_domain_vault_loss(q, r, domain_count, n)
    mc = monte_carlo_shared_vault_loss(q, r, domain_count, n, trials=20000, seed=22345 + i)
    mc_rows.append({
        'domain_failure_annual': q,
        'total_replicas': r,
        'domain_count': domain_count,
        'chunk_count': n,
        'analytical_probability': exact,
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

validation = pd.concat([limits, independent_validation], ignore_index=True)
validation.to_csv(RESULTS / 'validation.csv', index=False)

summary = {
    'model': 'Exact shared-domain vault-loss model. D global domains fail independently; each chunk independently chooses r distinct domains. Conditional on f failed domains, chunk loss uses the hypergeometric probability C(f,r)/C(D,r), and vault loss uses N independent chunk assignments.',
    'assumptions': {
        'chunk_size_mib': CHUNK_SIZE / (1024 * 1024),
        'vault_sizes_gb_decimal': VAULT_SIZES_GB,
        'domain_failure_annual': DOMAIN_FAILURE_ANNUAL,
        'total_replicas': TOTAL_REPLICAS,
        'domain_multipliers': DOMAIN_MULTIPLIERS,
        'target_annual_vault_loss': TARGET_ANNUAL_VAULT_LOSS,
        'scope': 'No-repair cross-chunk correlation model. Repair remains in S9; this spike isolates cross-chunk correlation.',
    },
    'limitations': [
        'No repair is modeled; this is a cross-chunk correlation stress test, not a complete durability model.',
        'Chunk domain assignments are random and independent across chunks.',
        'Domain failure rates are planning assumptions, not measurements.',
        'Repair capacity constraints and placement dynamics can change the direction and size of the correlation effect.',
    ],
    'validation': {
        'all_chunks_share_all_domains_max_absolute_difference': float(limits.absolute_difference.max()),
        'independent_chunk_formula_max_absolute_difference': float(independent_validation.absolute_difference.max()),
        'monte_carlo': mc_rows,
    },
}
(RESULTS / 'summary.json').write_text(json.dumps(summary, indent=2))

print('Rows:', len(results))
print('Validation max differences:', summary['validation']['all_chunks_share_all_domains_max_absolute_difference'], summary['validation']['independent_chunk_formula_max_absolute_difference'])
print('\nMonte Carlo validation:')
print(mc_df.to_string(index=False))
print('\nReference scenarios, total 5 replicas:')
refs = results[(results.total_replicas == 5) & (((results.vault_gb == 100) & (results.domain_failure_annual == 0.01)) | ((results.vault_gb == 1000) & (results.domain_failure_annual == 0.05)) | ((results.vault_gb == 10000) & (results.domain_failure_annual == 0.10)))]
print(refs[['vault_gb', 'domain_failure_annual', 'domain_count', 'shared_domain_vault_loss_probability', 'independent_chunk_vault_loss_probability', 'ratio_shared_over_independent']].to_string(index=False))

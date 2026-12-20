from pathlib import Path
import heapq
import json
import math

import numpy as np
import pandas as pd
from scipy.linalg import expm

WORK = Path(__file__).resolve().parent
WORK.mkdir(parents=True, exist_ok=True)

DAYS = 365.0
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MiB, provisional ADR-0015
VAULT_SIZES_GB = [100, 1000, 10000]  # decimal GB
PEER_FAILURE_ANNUAL = [0.01, 0.05, 0.10]
REPAIR_MEAN_DAYS = [1, 7, 30]
REPLICATION_FACTORS = [2, 3, 4, 5, 6]
TARGET_ANNUAL_VAULT_LOSS = 0.001


def chunk_loss_ctmc(peer_failure_annual, replication_factor, repair_mean_days, days=DAYS):
    """Probability a chunk loses all replicas within days.

    State k is the number of active replicas. Active replicas fail at rate k*lambda.
    Missing replicas repair at rate (r-k)*mu when k>0. State 0 is absorbing.
    Repair times are exponential with the supplied mean.
    """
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


def vault_loss(chunk_loss, chunk_count):
    if chunk_loss <= 0:
        return 0.0
    if chunk_loss >= 1:
        return 1.0
    return float(-np.expm1(chunk_count * np.log1p(-chunk_loss)))


def chunk_count(vault_gb):
    return int(math.ceil(vault_gb * 1e9 / CHUNK_SIZE))


rows = []
for vault_gb in VAULT_SIZES_GB:
    n = chunk_count(vault_gb)
    for q in PEER_FAILURE_ANNUAL:
        for repair_days in REPAIR_MEAN_DAYS:
            for r in REPLICATION_FACTORS:
                p_chunk = chunk_loss_ctmc(q, r, repair_days)
                p_vault = vault_loss(p_chunk, n)
                rows.append({
                    'vault_gb': vault_gb,
                    'chunk_count': n,
                    'peer_failure_annual': q,
                    'repair_mean_days': repair_days,
                    'replication_factor': r,
                    'chunk_loss_probability': p_chunk,
                    'vault_loss_probability': p_vault,
                })

results = pd.DataFrame(rows)
results.to_csv(WORK / 'ctmc_results.csv', index=False)

recommendations = []
for vault_gb in VAULT_SIZES_GB:
    for q in PEER_FAILURE_ANNUAL:
        for repair_days in REPAIR_MEAN_DAYS:
            subset = results[
                (results.vault_gb == vault_gb)
                & (results.peer_failure_annual == q)
                & (results.repair_mean_days == repair_days)
            ]
            feasible = subset[subset.vault_loss_probability <= TARGET_ANNUAL_VAULT_LOSS]
            min_r = int(feasible.replication_factor.min()) if not feasible.empty else None
            default = subset[subset.replication_factor == 3].iloc[0]
            recommendations.append({
                'vault_gb': vault_gb,
                'peer_failure_annual': q,
                'repair_mean_days': repair_days,
                'default_r3_vault_loss_probability': default.vault_loss_probability,
                'min_replication_factor_for_target': min_r,
                'target_annual_vault_loss': TARGET_ANNUAL_VAULT_LOSS,
            })
rec_df = pd.DataFrame(recommendations)
rec_df.to_csv(WORK / 'recommendations.csv', index=False)

# Translate total-replica requirements into remote replication when the user's
# complete copy counts as one additional independent replica.
translation_rows = []
for repair_days in REPAIR_MEAN_DAYS:
    for vault_gb, q in [(100, 0.01), (1000, 0.05), (10000, 0.10)]:
        row = rec_df[
            (rec_df.vault_gb == vault_gb)
            & (rec_df.peer_failure_annual == q)
            & (rec_df.repair_mean_days == repair_days)
        ].iloc[0]
        total_required = int(row.min_replication_factor_for_target)
        total4 = results[
            (results.vault_gb == vault_gb)
            & (results.peer_failure_annual == q)
            & (results.repair_mean_days == repair_days)
            & (results.replication_factor == 4)
        ].iloc[0]
        translation_rows.append({
            'vault_gb': vault_gb,
            'peer_failure_annual': q,
            'repair_mean_days': repair_days,
            'min_total_replicas_for_target': total_required,
            'remote_replicas_with_own_complete_copy': max(0, total_required - 1),
            'total4_vault_loss_probability': total4.vault_loss_probability,
        })
pd.DataFrame(translation_rows).to_csv(WORK / 'own_copy_translation.csv', index=False)

# Analytical limiting case: no repair means chunk loss = q**r.
limit_rows = []
for q in PEER_FAILURE_ANNUAL:
    for r in [2, 3, 4]:
        numeric = chunk_loss_ctmc(q, r, repair_mean_days=1e12)
        analytical = q ** r
        limit_rows.append({
            'peer_failure_annual': q,
            'replication_factor': r,
            'ctmc_no_repair': numeric,
            'analytical_q_pow_r': analytical,
            'absolute_difference': abs(numeric - analytical),
        })
limits = pd.DataFrame(limit_rows)
limits.to_csv(WORK / 'analytical_limits.csv', index=False)
assert (limits.absolute_difference < 1e-10).all(), limits

# Event-driven Monte Carlo validation on synthetic stress cases.
def monte_carlo_chunk_loss(q, r, repair_mean_days, trials, seed, days=DAYS):
    rng = np.random.default_rng(seed)
    lam = -math.log(1.0 - q) / days
    lost = 0
    for _ in range(trials):
        events = []
        active = set()
        next_id = 0
        for _ in range(r):
            rid = next_id
            next_id += 1
            active.add(rid)
            t = float(rng.exponential(1.0 / lam))
            if t <= days:
                heapq.heappush(events, (t, 0, rid))  # failure before repair at same time
        is_lost = False
        while events:
            t, kind, rid = heapq.heappop(events)
            if t > days or is_lost:
                break
            if kind == 0:  # failure
                if rid not in active:
                    continue
                active.remove(rid)
                if not active:
                    is_lost = True
                    break
                repair_t = t + float(rng.exponential(repair_mean_days))
                heapq.heappush(events, (repair_t, 1, rid))
            else:  # repair completes
                if rid in active:
                    continue
                new_id = next_id
                next_id += 1
                active.add(new_id)
                failure_t = t + float(rng.exponential(1.0 / lam))
                if failure_t <= days:
                    heapq.heappush(events, (failure_t, 0, new_id))
        if is_lost:
            lost += 1
    p = lost / trials
    se = math.sqrt(p * (1 - p) / trials) if trials else 0.0
    return {'probability': p, 'standard_error': se, 'losses': lost, 'trials': trials}

mc_rows = []
for i, (q, r, repair_days) in enumerate([(0.5, 2, 30), (0.5, 3, 365)]):
    exact = chunk_loss_ctmc(q, r, repair_days)
    mc = monte_carlo_chunk_loss(q, r, repair_days, trials=20000, seed=12345 + i)
    mc_rows.append({
        'peer_failure_annual': q,
        'replication_factor': r,
        'repair_mean_days': repair_days,
        'ctmc_probability': exact,
        'monte_carlo_probability': mc['probability'],
        'monte_carlo_standard_error': mc['standard_error'],
        'monte_carlo_losses': mc['losses'],
        'monte_carlo_trials': mc['trials'],
        'absolute_difference': abs(exact - mc['probability']),
    })
mc_df = pd.DataFrame(mc_rows)
mc_df.to_csv(WORK / 'monte_carlo_validation.csv', index=False)
for row in mc_rows:
    assert row['absolute_difference'] <= 4 * row['monte_carlo_standard_error'] + 1e-12, row

# Integrity challenge overhead. Planning assumptions, not protocol constants.
HASH_BYTES = 32
REQUEST_BYTES = 256
RESPONSE_METADATA_BYTES = 1024
BLOCK_SIZES = [4 * 1024, 64 * 1024]
SHARD_CHUNKS = [64, 256, 1024]
CHECK_INTERVALS_DAYS = [1, 7, 30]
overhead_rows = []
for block_bytes in BLOCK_SIZES:
    for shard_chunks in SHARD_CHUNKS:
        depth = math.ceil(math.log2(shard_chunks))
        proof_bytes = depth * HASH_BYTES
        response_bytes = block_bytes + proof_bytes + RESPONSE_METADATA_BYTES
        total_challenge_bytes = REQUEST_BYTES + response_bytes
        shard_bytes = shard_chunks * CHUNK_SIZE
        shards_per_tb = 1e12 / shard_bytes
        for interval_days in CHECK_INTERVALS_DAYS:
            challenges_per_year = DAYS / interval_days
            annual_bytes_per_tb = shards_per_tb * challenges_per_year * total_challenge_bytes
            overhead_rows.append({
                'block_bytes': block_bytes,
                'shard_chunks': shard_chunks,
                'shard_size_mib': shard_bytes / (1024 * 1024),
                'merkle_depth': depth,
                'proof_bytes': proof_bytes,
                'response_bytes': response_bytes,
                'bandwidth_per_verified_block_ratio': total_challenge_bytes / block_bytes,
                'check_interval_days': interval_days,
                'challenges_per_shard_year': challenges_per_year,
                'annual_challenge_gb_per_tb_stored': annual_bytes_per_tb / 1e9,
            })
overhead = pd.DataFrame(overhead_rows)
overhead.to_csv(WORK / 'challenge_overhead.csv', index=False)

summary = {
    'model': 'Continuous-time Markov chain with independent peers and exponential repair; vault loss assumes chunk independence.',
    'assumptions': {
        'chunk_size_mib': CHUNK_SIZE / (1024 * 1024),
        'vault_sizes_gb_decimal': VAULT_SIZES_GB,
        'peer_failure_annual': PEER_FAILURE_ANNUAL,
        'repair_mean_days': REPAIR_MEAN_DAYS,
        'replication_factors': REPLICATION_FACTORS,
        'target_annual_vault_loss': TARGET_ANNUAL_VAULT_LOSS,
        'challenge_request_bytes': REQUEST_BYTES,
        'challenge_response_metadata_bytes': RESPONSE_METADATA_BYTES,
        'merkle_hash_bytes': HASH_BYTES,
    },
    'limitations': [
        'Independent peers and chunks; correlated failures are not modeled.',
        'Exponential repair times; fixed repair delays may differ.',
        'Vault loss assumes chunk independence, which can underestimate correlated loss.',
        'Challenge metadata sizes are planning assumptions.',
    ],
    'analytical_limit_max_absolute_difference': float(limits.absolute_difference.max()),
    'monte_carlo_validation': mc_rows,
}
(WORK / 'summary.json').write_text(json.dumps(summary, indent=2))

print('CTMC rows:', len(results))
print('Analytical limit max difference:', summary['analytical_limit_max_absolute_difference'])
print('Monte Carlo validation:')
print(mc_df.to_string(index=False))
print('\nDefault r=3, repair mean 7 days:')
print(rec_df[rec_df.repair_mean_days == 7].to_string(index=False))
print('\nChallenge overhead, 64 KiB blocks:')
print(overhead[overhead.block_bytes == 65536].to_string(index=False))

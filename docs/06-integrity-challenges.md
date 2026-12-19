# 06 - Integrity challenges (remote storage verification)

Status: draft

## Goal

Detect, quickly and cheaply, that a remote provider is no longer (or never was) storing the shards it claims to hold, so the repair loop can act before data is lost.

## Design requirements

1. Challenges must be cheap: spot-check small pieces, not whole files.
2. Challenges must be unforgeable by a peer that does not store the data: a peer must not be able to answer by fetching the chunk from elsewhere on demand.
3. Challenges must be bandwidth-asymmetric: verify 100 GB with kilobytes of traffic.
4. Failure scoring over time, not single-shot judgment.

## Sketch (proof-of-data-possession style)

- For each shard, the owner stores per-chunk integrity metadata: a Merkle tree over the ciphertext chunks plus per-block MACs keyed with a secret the owner holds.
- Periodically (randomized interval), the owner sends a challenge: "prove you hold block i of shard s": respond with block i (small, e.g. 4-64 KB) plus the Merkle proof.
- Short response deadline (e.g. 60-120 s) makes fetch-on-demand impractical, especially if shards are erasure-coded across peers so no single fetch source exists.
- Randomize challenge timing and block index. Never predictable.

## Scoring and action

- Sliding-window pass rate per provider.
- Below threshold: stop sending new shards, start eviction and re-replication.
- Challenges double as liveness checks feeding the placement/repair loop.

## Open questions

- Exact scheme: MAC-based PDP vs Merkle-only vs full PoR (Sentinel/HAIL style). Trade-off: cryptographic strength vs complexity vs overhead. Spike needed.
- Challenge frequency vs battery/network cost on owner side (owner may be a phone).
- Behavior of a malicious provider proxying challenges to another honest provider that holds a copy. Partially mitigated by short deadlines and erasure coding.

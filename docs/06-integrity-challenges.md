# 06 - Integrity challenges (remote storage verification)

Status: draft. Placement and checking policy is defined in ADR-0014, with the replication default updated by ADR-0018 and the direct peer service model in ADR-0030.

## Goal

Detect, quickly and cheaply, that a remote provider is no longer (or never was) storing the shards it claims to hold, so the repair loop can act before data is lost.

## Design requirements

1. Challenges must be cheap: spot-check small pieces, not whole files.
2. Challenges must be unforgeable by a peer that does not store the data: a peer must not be able to answer by fetching the chunk from elsewhere on demand.
3. Challenges must be bandwidth-asymmetric: verify 100 GB with kilobytes of traffic.
4. Failure scoring over time, not single-shot judgment.

## Placement and checking policy (ADR-0014 and ADR-0018)

- Default profile: 4 remote replicas plus at least one complete user-owned copy when one exists (ADR-0012), and a randomized 7-day check interval per remote shard, with jitter. ADR-0018 sets the replication default; phone-only setups require separate review under ADR-0029. The checking interval and shard/challenge units remain provisional planning defaults, not protocol constants.
- Users can request higher replication factor and shorter check interval. The app shows the effective policy and resource cost.
- A storage node may advertise a minimum accepted check interval, which is the maximum checking frequency it accepts.
- Placement requests carry the requested replication factor and check interval. A node accepts, negotiates, or refuses. The app must not silently downgrade; the user must explicitly accept a weaker policy or choose another peer.
- Placement requests also carry the failure-domain policy and excluded domain IDs from ADR-0022 and docs/12. Strict placement requires disjoint domain sets and independent attestation for external peers (ADR-0023); unknown or conflicting metadata does not satisfy it.
- Policy changes apply to new placements and trigger upgrade or repair of existing placements where possible.
- Liveness heartbeats are separate from integrity checks and may be more frequent.

## Sketch (proof-of-data-possession style)

- For each shard, the owner stores per-chunk integrity metadata: a Merkle tree over the ciphertext chunks plus per-block MACs keyed with a secret the owner holds.
- Periodically, with randomized timing and jitter, the owner sends a challenge: prove you hold block i of shard s. Respond with block i, small, e.g. 4-64 KB, plus the Merkle proof.
- Short response deadline, e.g. 60-120 s, makes fetch-on-demand impractical, especially if shards are erasure-coded across peers so no single fetch source exists.
- Randomize challenge timing and block index. Never predictable.

## Direct subscription peers

For a supported subscription service, the service peer can respond to challenges and perform approved integrity and repair transfers directly with other storage peers under ADR-0030. The phone is not required to relay bulk data. Challenge initiation and autonomous repair while the phone is offline remain later-phase delegation design.

## Scoring and action

- Sliding-window pass rate per provider.
- Below threshold: stop sending new shards, start eviction and re-replication.
- Challenges double as liveness checks feeding the placement/repair loop, although heartbeats provide faster availability detection.

## Open questions

- Exact check interval and whether the provisional 7-day default remains appropriate.
- Exact challenge unit: shard, chunk group, or provider, and how defaults scale with vault size.
- Exact scheme: MAC-based PDP vs Merkle-only vs full PoR. Trade-off: cryptographic strength vs complexity vs overhead. Spike needed.
- Node limit granularity: per shard, per provider, or per client, and how limits are advertised.
- Interaction with erasure coding and user-requested replication factor.
- Challenge frequency vs battery/network cost on owner side, especially when the owner is a phone.
- Behavior of a malicious provider proxying challenges to another honest provider that holds a copy. Partially mitigated by short deadlines and erasure coding.
- Challenge initiation and repair delegation for subscription peers while the phone is offline (ADR-0030).


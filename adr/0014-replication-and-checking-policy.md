# ADR-0014: Default and negotiable replication and integrity-checking policy

Status: accepted

## Context

Distributed storage needs both durability and detection of peers that no longer store data. Users have different criticality and cost requirements. Storage nodes need protection against excessive checking requests. The policy must be negotiated without silently weakening a user's requested guarantees.

## Decision

1. **Default policy profile.** New placements default to replication factor 3 and a randomized check interval of 7 days per remote shard, with jitter. These are provisional planning defaults, to be tuned after the durability target and spike S5. They are not protocol constants. The store specification must define the shard and challenge unit; the default assumes one randomized spot check per remote shard per interval.
2. **User override.** Users can request a higher replication factor and a shorter check interval. The app displays the effective policy and its resource cost. Placement and repair maintain the requested replication where capacity allows.
3. **Node limits and negotiation.** A storage node may advertise limits, including a minimum accepted check interval, which is the maximum checking frequency it accepts. A placement request carries the requested replication factor and check interval. The node accepts, negotiates, or refuses. The app must not silently downgrade: if a node cannot meet the request, the user must explicitly accept a weaker policy or select another peer.
4. **Policy changes.** Policy changes apply to new placements and trigger upgrade or repair of existing placements where possible. Liveness heartbeats are separate from integrity checks and may be more frequent.
5. **Accounting.** Higher replication and checking increase provider load and may affect barter accounting or provider acceptance. The protocol does not require payment.

## Consequences

- Peers must advertise capacity, uptime, and checking limits; clients must negotiate placement policy.
- The UI must show effective replication and checking frequency and warn when a request cannot be satisfied.
- Challenge overhead and barter accounting must account for user-requested higher frequencies.
- Default values remain provisional until the durability target and spike S5 are complete.

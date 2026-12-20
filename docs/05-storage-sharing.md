# 05 - Storage sharing (barter network)

Status: draft, v2. MVP ships with this stubbed.

## Model

A user opts in as a **provider**: they allocate spare disk to other users' encrypted shards. In exchange they may place their own shards on other providers. No money, no tokens, no central broker for data.

## What a peer never gets

- Plaintext. Shards are opaque ciphertext blobs.
- Keys. Ever.
- Exact knowledge of what the data is (only volume, timing, and protocol metadata).

## Discovery

Discovery uses independent directory servers listed on the official website (ADR-0013). Directory records are pseudonymous and signed by the stable user identity key. Directories are discovery-only and never hold data or private keys. Provider-operated directories are allowed with the same metadata caveats.

## Economic design problems

### Bootstrap problem
A new user has no capacity to trade. Resolution: the sharing tier unlocks progressively. A new user's data starts fully redundant on their own devices; as they contribute verified capacity and pass integrity checks, they earn placement quota on the network.

### Reciprocity accounting
Each pair of users tracks contribution vs consumption (bytes stored, uptime, challenge pass rate). Imbalance leads to throttling, then eviction of remote shards. The ledger is local per pair; no global ledger in v1.

### Quality asymmetry
A 2 TB always-on desktop is worth more than a 32 GB phone. Providers advertise: capacity, uptime class, network type. Consumers choose placements by rating. Reputation is per-pair and optionally gossip-based (later).

### Churn and durability
Providers go offline permanently. The repair loop (see 06) re-places shards. Durability target must be defined numerically (e.g. annual data loss probability) and drive replication factor and challenge frequency.

## Anti-abuse

- Sybil identities: identity costs (device attestation? proof of capacity?) TBD.
- Fake capacity: integrity challenges with short deadlines detect storage that does not exist.
- Collusion to fake accounting: keep accounting per-pair and verified by actual data transfers.

## Open questions

- Minimum device requirements to be a provider (disk, uptime, unmetered network?).
- Reputation gossip and Sybil resistance for stranger sharing.
- Directory query privacy and anonymous access (ADR-0013).
- What metadata does discovery reveal, and to whom?

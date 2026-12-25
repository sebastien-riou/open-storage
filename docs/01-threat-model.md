# 01 - Threat model

Status: draft

## Assets to protect

- User file contents (confidentiality, integrity, availability).
- Keys and recovery material.
- Metadata: file names, sizes, timing, social graph (who stores whose data), to the extent feasible.
- The integrity of the sharing economy: honest accounting of contributions.

## Adversaries

| Adversary | Capabilities | Priority |
|---|---|---|
| Curious peer | Stores another user's encrypted shards, tries to read them | Must defend (core promise) |
| Lazy peer | Loses or deletes data, fakes integrity challenges, stores nothing but answers challenges by fetching elsewhere | Must defend |
| Malicious peer | Actively manipulates the protocol: fake challenge answers, collusion, Sybil identities, poisoning another user's storage | Must partially defend; full defense can come later |
| Commercial storage provider (ADR-0011) | Operates infrastructure for subscribers: sees volume/timing metadata and connection graphs; can refuse service, go offline, or be compromised/bankrupt | Must defend confidentiality fully; availability via redundancy; metadata exposure is an accepted, documented trade-off |
| Directory operator (ADR-0013) | Sees queries, handles, IP addresses, timing, and potentially sharing relationships; can censor or serve stale identity records | Must defend confidentiality and record integrity; metadata exposure is accepted and documented |
| Local attacker | Has one of the user's devices: malware, stolen laptop/phone | Should defend (at-rest encryption, key hygiene) |
| Network observer | Sees traffic: ISP, public Wi-Fi, relay operators | Should defend (encrypt transport, limit metadata leakage) |
| Compromised bootstrap | Tampered app, fake discovery directory | Must mitigate (code signing, pinning, signed records, multiple directories) |

## Explicit assumptions

- The user's devices are trusted at the moment of encryption/decryption. If a device is fully compromised while unlocked, we do not defend against live extraction (out of scope for v1).
- Peers storing shards are NOT trusted: never trusted with plaintext, never trusted for challenge answers without verification design, never trusted for durability alone (redundancy handles that).
- Commercial providers and directory operators are not trusted for content, vault keys, or recovery material. A subscription service may hold its own scoped peer identity key, which cannot decrypt vault data (ADR-0030). Directory records are verified with user signatures.
- We do not defend against a global traffic-analysis adversary in v1.

## Trust boundaries

1. Device boundary: everything inside a device is trusted; everything crossing it is encrypted.
2. Peer boundary: shards are opaque blobs; peers only learn approximate volume and timing.
3. Provider boundary (ADR-0011, ADR-0030): provider infrastructure additionally learns which subscriber stores what volume and when, and the subscriber connection graph. Its scoped peer identity key is separate from vault keys. Accepted trade-off, mitigations listed in docs/10.
4. Directory boundary (ADR-0013): directory operators learn identities, addresses, queries, and potentially sharing relationships, never data, vault keys, or recovery material. Signed records prevent undetected modification.

## Open questions

- How much metadata can we reduce for directory queries without breaking discovery, such as relayed or anonymous access? Later-phase work.
- How much metadata can we reduce for provider subscribers without breaking the protocol, such as padding or batching? Later-phase work (docs/10).

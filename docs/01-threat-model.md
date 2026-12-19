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
| Local attacker | Has one of the user's devices: malware, stolen laptop/phone | Should defend (at-rest encryption, key hygiene) |
| Network observer | Sees traffic: ISP, public Wi-Fi, relay operators | Should defend (encrypt transport, limit metadata leakage) |
| Compromised bootstrap | Tampered app, fake discovery directory | Must mitigate (code signing, pinning) |

## Explicit assumptions

- The user's devices are trusted at the moment of encryption/decryption. If a device is fully compromised while unlocked, we do not defend against live extraction (out of scope for v1).
- Peers storing shards are NOT trusted: never trusted with plaintext, never trusted for challenge answers without verification design, never trusted for durability alone (redundancy handles that).
- We do not defend against a global traffic-analysis adversary in v1.

## Trust boundaries

1. Device boundary: everything inside a device is trusted; everything crossing it is encrypted.
2. Peer boundary: shards are opaque blobs; peers only learn approximate volume and timing.
3. Directory/discovery boundary (if any): learns identities and addresses, never data.

## Open questions

- Do we assume peers can observe which shards belong to the same user? If yes, what does that leak?
- Is a discovery/directory service needed for sharing, and if so what does it learn?

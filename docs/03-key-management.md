# 03 - Key management

Status: draft, decision pending. This is the highest-risk UX area.

## Key inventory (sketch)

- **Root secret / identity**: from which everything is derived.
- **Per-device keypair**: authenticates a device to the user's other devices.
- **Data encryption key(s)**: encrypt chunk contents; wrapped by keys derived from the root secret.
- **Signing keys**: for manifests and for challenge responses.

## The recovery problem

Losing the root secret means losing all data. This collides with "easy to use". Options to evaluate:

| Option | Pros | Cons |
|---|---|---|
| Recovery phrase (BIP39-like) | Standard, offline, user-understood | Users write it down badly, lose it, phishable |
| Passphrase-derived (argon2/kdf) | Familiar | Weak passphrases; no rotation |
| Key escrow among own devices | Convenient | All devices lost = all keys lost |
| Social recovery (n-of-m trusted contacts hold shares) | Survives many failures | Complexity, social friction, contacts must be tech-capable |
| Cloud-encrypted escrow (key wrapped under passphrase) | Easy | Depends on a third party; phishing surface |

Likely shape: per-device keypairs + a recovery phrase for the root secret, with optional social recovery later. To be decided in an ADR after spike/prototyping.

## Rotation and revocation

- A lost device must be removable without re-encrypting everything: chunk keys wrapped per-device, so revoking a device only re-wraps.
- Shared folders (future): revoking a member requires re-keying that folder's data keys.

## Rules we should adopt early

1. Never send a key to any peer.
2. All crypto decisions documented in ADRs with alternatives considered.
3. Use established primitives (libsodium/AES-GCM + XChaCha20, Ed25519/X25519, Argon2id); no custom cryptography.

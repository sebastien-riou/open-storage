# 03 - Key management

Status: draft, decision pending on recovery (ADR-0008 and ADR-0009 cover algorithms and agility).

## Key inventory (sketch)

- **Root secret / identity**: from which everything is derived.
- **Per-device keypairs**: hybrid (ADR-0008): X25519 + ML-KEM-768 for establishment and wrapping, Ed25519 + ML-DSA-65 for signatures.
- **Container (folder) data keys**: symmetric, wrapped under parent keys up to the root secret (ADR-0006). These never leave the vault un-wrapped except to a verified recipient's public key.
- **Signing keys**: hybrid, used for manifests and challenge/invitation signatures.

## Post-quantum posture (ADR-0008, ADR-0009)

- Hybrid asymmetric crypto from day one, per ANSSI/BSI guidance: classical + PQC in every asymmetric operation.
- Data at rest is symmetric (AES-256-GCM / XChaCha20-Poly1305, 256-bit keys): quantum-resistant as designed, no asymmetric crypto in the data path.
- All formats carry algorithm identifiers and are size-agnostic, so suites can rotate without format changes (ADR-0009).
- Key sizes: ML-DSA-65 signatures ~3.3 KB, ML-KEM-768 public keys ~1.2 KB. Manifests and invitations are designed for multi-kilobyte cryptographic material.

## The recovery problem

Losing the root secret means losing all data. This collides with "easy to use". Options to evaluate:

| Option | Pros | Cons |
|---|---|---|
| Recovery phrase (BIP39-like) | Standard, offline, user-understood | Users write it down badly, lose it, phishable |
| Passphrase-derived (Argon2id) | Familiar | Weak passphrases; no rotation |
| Key escrow among own devices | Convenient | All devices lost = all keys lost |
| Social recovery (n-of-m trusted contacts hold shares) | Survives many failures | Complexity, social friction, contacts must be tech-capable |
| Cloud-encrypted escrow (key wrapped under passphrase) | Easy | Depends on a third party; phishing surface |

Likely shape: per-device keypairs + a recovery phrase for the root secret, with optional social recovery later. The phrase seeds the full hybrid key tree (classical and PQC keypairs are derived from it), so recovery restores every algorithm in use. To be decided in ADR-0010 after spike/prototyping.

## Rotation and revocation

- A lost device must be removable without re-encrypting everything: chunk content keys are wrapped per container (ADR-0006), so revoking a device re-wraps keys only.
- Shared folders: revoking a member means dropping their wrapped key and rotating the container key (metadata-only, ADR-0006).
- Algorithm rotation: per-container suite migration is a supported metadata operation (ADR-0009).

## Rules we adopt early

1. Never send a key to any peer.
2. All crypto decisions documented in ADRs with alternatives considered.
3. Use established, standards-track primitives (FIPS 203/204/205, X25519, Ed25519, Argon2id, AES-256-GCM/XChaCha20); no custom cryptography, no home-made combiners beyond well-studied hybrid patterns (X25519MLKEM768-style).
4. Every primitive sits behind the agility layer (ADR-0009).

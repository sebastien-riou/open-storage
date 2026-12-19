# 03 - Key management

Status: draft, decision pending on recovery (ADR-0008 and ADR-0009 cover algorithms and agility).

## Key inventory (sketch)

- **Root secret / identity**: from which everything is derived.
- **Per-device keypairs**: hybrid (ADR-0008): X25519 + ML-KEM-768 for establishment and wrapping, Ed25519 + ML-DSA-65 for signatures.
- **Container (folder) data keys**: symmetric, wrapped under parent keys up to the root secret (ADR-0006). These never leave the vault un-wrapped except to a verified recipient's public key.
- **Signing keys**: hybrid, used for manifests and challenge/invitation signatures.

## One identity, one keypair per device

Every device gets its OWN long-term signing keypair. Devices never share a long-term key. Reasons:

1. **Revocation is the killer argument.** With a shared key, removing a lost device means re-keying everything everywhere: the surviving devices hold the same key as the thief. With per-device keys, revoking a device removes its entry from the vault's device list; nothing else rotates.
2. **Compromise isolation.** One key in many places multiplies theft surface. Each device keypair lives only on its device, ideally hardware-backed (iOS Secure Enclave, Android StrongBox, TPM), which is only possible if the private key never has to be exported to siblings.
3. **Attribution and audit.** Every manifest update, invitation, and challenge response carries a device signature, so the product can answer "which device made this change?" when debugging conflicts or investigating a suspected compromised device. A shared key makes all devices indistinguishable.
4. **Protocol hygiene.** Authenticated key establishment (PQXDH-style hybrid handshakes, ADR-0008) assumes each party presents its own identity key. Two devices sharing one long-term identity confuses transcript binding.

How devices stay linked to one identity:

- Each device generates its keypairs locally (hybrid: X25519 + ML-KEM-768, Ed25519 + ML-DSA-65) and never exports private keys.
- The device's public keys are **certified into the vault**: signed by the root identity (or by an existing authorized device), stored in the vault's device list, which is itself synced.
- Adding a device = an enrollment ceremony (QR scan / fingerprint verification, then sign its public keys into the device list).
- Revoking a device = removing its entry. Its historical signatures remain verifiable (old public key retained or archived), but it can no longer authenticate new actions.

Nuance: the **root secret** is shared across devices by design (each device needs it to read the vault). That is inherent to the sync model, and it is why the recovery decision (ADR-0010) matters: per-device keys protect ACTIONS, the root secret protects DATA ACCESS. The two threat models are different and are documented separately.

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
5. One identity, one keypair per device, all certified under the root, revocable individually.

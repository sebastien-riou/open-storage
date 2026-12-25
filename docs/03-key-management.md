# 03 - Key management

Status: draft. Recovery is decided in ADR-0010, directory discovery and stable user identity in ADR-0013; algorithms and agility are covered by ADR-0008 and ADR-0009. Scoped subscription peer identity is covered by ADR-0030.

## Key inventory

- **Recovery phrase**: 24-word BIP39-style phrase with optional passphrase. Offline root of trust, used at setup and disaster restore.
- **Root key**: derived from the recovery phrase. Each enrolled device holds a wrapped copy protected by its OS or hardware keystore.
- **Stable user identity keypair**: generated at vault creation for sharing and directory records. The public key remains stable; the private key is wrapped under the root key and distributed to devices (ADR-0013).
- **Per-device keypairs**: hybrid (ADR-0008): X25519 + ML-KEM-768 for establishment and wrapping, Ed25519 + ML-DSA-65 for signatures.
- **Scoped storage-peer identity keypair**: held by a provider-operated subscription service for peer authentication, integrity checks, and barter accounting. It is separate from vault keys and cannot decrypt vault data (ADR-0030).
- **Container (folder) data keys**: symmetric, wrapped under parent keys up to the root key (ADR-0006). They are exposed only in wrapped form to verified recipients.
- **Signing keys**: hybrid, used for manifests and challenge or invitation signatures.

## Device keys and user identity

Every device gets its OWN long-term signing keypair. Devices never share a long-term device key. Reasons:

1. **Revocation is the killer argument.** With a shared device key, removing a lost device means re-keying everything everywhere: surviving devices hold the same key as the thief. With per-device keys, revoking a device removes its entry from the vault device list; nothing else rotates.
2. **Compromise isolation.** Each device keypair lives only on its device, ideally hardware-backed (iOS Secure Enclave, Android StrongBox, TPM), which is only possible if the private key never has to be exported to siblings.
3. **Attribution and audit.** Every manifest update, invitation, and challenge response carries a device signature, so the product can answer which device made a change when debugging conflicts or investigating a suspected compromised device.
4. **Protocol hygiene.** Authenticated key establishment assumes each party presents its own identity key. Two devices sharing one long-term identity confuses transcript binding.

Provider-operated subscription services are storage peers, not enrolled user devices. Under ADR-0030, each service holds a separate scoped storage-peer identity keypair for protocol authentication and barter accounting. This key is not a vault key and cannot decrypt vault data. No recovery phrase, raw root key, vault private key, container key, or content key is sent to the service.

The stable user identity keypair is different from device keys. It identifies the user across devices and root rotation for sharing and directory records. Its private key is wrapped under the root key and distributed to devices; root rotation re-wraps it without changing the public identity.

## Root key distribution and QR enrollment

The recovery phrase is not copied to every device. Enrollment works as follows:

1. The new device generates its hybrid keypair locally and never exports private keys.
2. A QR code carries one-time public enrollment data: signed invitation, device public keys, nonce or challenge, and vault identifier. It never carries the recovery phrase or raw root key.
3. The devices verify fingerprints or signatures.
4. The existing device wraps the root key to the new device's KEM public key and sends it over the encrypted P2P channel.
5. The new device unwraps and protects the root key, and its public keys are certified into the synced vault device list.

Revoking a device removes its entry and wrapped root key. Its historical signatures remain verifiable if its old public key is retained or archived, but it can no longer authenticate new actions.

## Recovery and root rotation (ADR-0010, ADR-0013)

At setup the app generates the 24-word phrase, shows the words individually, and asks the user to select them back. An optional passphrase is offered as a 25th word. The phrase deterministically derives the root key and per-device key tree.

Disaster restore: install the app, choose restore, enter the phrase and optional passphrase, derive the root, fetch the vault from any reachable peer, unwrap the stable user identity private key, derive device keys, and enroll the new device.

If the phrase or root key is compromised, remaining clean devices rotate the root and re-wrap container keys and the stable user identity private key without re-encrypting chunk ciphertexts or changing the public user identity. Compromised devices are revoked and clean devices re-enrolled. Data already accessed by an attacker cannot be recovered retroactively.

Social recovery, Shamir splits, and cloud escrow are deferred. Encrypted cloud backup of the vault is a convenience sync source, not a recovery-key store.

## Post-quantum posture (ADR-0008, ADR-0009)

- Hybrid asymmetric crypto from day one, per ANSSI/BSI guidance: classical + PQC in every asymmetric operation.
- Data at rest uses AES-256-GCM with 256-bit keys: quantum-resistant as designed, no asymmetric crypto in the data path (ADR-0016).
- All formats carry algorithm identifiers and are size-agnostic, so suites can rotate without format changes (ADR-0009).
- Key sizes: ML-DSA-65 signatures ~3.3 KB, ML-KEM-768 public keys ~1.2 KB. Manifests and invitations are designed for multi-kilobyte cryptographic material.

## Rotation and revocation

- A lost device is removable without re-encrypting everything: remove its device-list entry and wrapped root key.
- Shared folders: revoking a member means dropping their wrapped key and rotating the container key (metadata-only, ADR-0006).
- Root compromise: rotate the root and re-wrap container keys and the user identity private key using the ADR-0010 and ADR-0013 runbook.
- Algorithm rotation: per-container suite migration is a supported metadata operation (ADR-0009).

## Rules we adopt early

1. Never send a vault key or recovery material to any peer. A subscription service's own scoped peer identity key is separate and cannot decrypt vault data (ADR-0030).
2. Never put the recovery phrase or raw root key in a QR code.
3. Keep the public user identity stable across root rotation (ADR-0013).
4. All crypto decisions documented in ADRs with alternatives considered.
5. Use established, standards-track primitives (FIPS 203/204/205, X25519, Ed25519, Argon2id, AES-256-GCM); no custom cryptography, no home-made combiners beyond well-studied hybrid patterns (X25519MLKEM768-style).
6. Every primitive sits behind the agility layer (ADR-0009).
7. One identity, one keypair per user device, all certified under the root, revocable individually. Provider-operated storage peers use the separate scoped identity defined in ADR-0030.

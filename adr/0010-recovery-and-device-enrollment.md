# ADR-0010: Recovery phrase is the root of trust; QR enrollment is the daily device onboarding path

Status: accepted

## Context

The root secret must survive total device loss and be recoverable by non-technical users without trusting a third party. Per-device keys protect actions and allow individual revocation, but every device that reads the vault needs access to the root key. PQC key material must also be recoverable, and crypto-agility requires old keys to remain derivable.

## Decision

1. **Recovery phrase as root of trust.** Vault creation generates a 24-word BIP39-style recovery phrase (256 bits). An optional passphrase, effectively a 25th word, is supported. The phrase deterministically seeds the full hybrid key tree using versioned derivation paths and deterministic key generation, so classical and post-quantum keys are restored together and old suite keys remain derivable.
2. **The phrase is used only at setup and disaster restore.** Daily device onboarding uses QR-based enrollment. A QR code carries one-time public enrollment data: a signed invitation, device public keys, a nonce or challenge, and a vault identifier. It never carries the recovery phrase or raw root key.
3. **Wrapped root distribution.** The new device generates its own hybrid keypair locally. After QR enrollment and fingerprint or signature verification, the existing device wraps the root key to the new device's KEM public key and sends it over the encrypted P2P channel. The new device unwraps and protects it, and its public keys are certified into the vault device list. Root key copies are protected by the device OS or hardware keystore.
4. **Setup confirmation.** During setup the app shows the phrase words individually and asks the user to select them back. It offers the optional passphrase and explains that losing the phrase means losing data access if no other device survives.
5. **Restore flow.** Install the app, choose restore, enter the phrase and optional passphrase, derive the root, fetch the vault from any reachable peer (own devices, home node, or providers under ADR-0011), derive device keys, and enroll the new device.
6. **Root rotation runbook.** If the phrase or root key is compromised, remaining clean devices rotate the root and re-wrap all container keys. This is a metadata operation under ADR-0006 and does not re-encrypt chunk ciphertexts. Compromised devices are revoked and clean devices re-enrolled. Data already accessed by an attacker cannot be made unreadable retroactively.
7. **Deferred options.** Social recovery, Shamir splits, and cloud escrow are deferred. An encrypted cloud backup of the vault may be offered as a convenience sync source, but it is not a recovery-key store.

## Consequences

- The recovery phrase becomes a high-assurance offline artifact rather than a secret typed during normal use, reducing phishing exposure.
- Root rotation requires at least one clean enrolled device. Without one, a compromised root means full vault compromise.
- Recovery restores all current and future derivable suite keys; format agility remains required for algorithm changes that are not derivable from the root.
- Enrollment and restore flows must be tested on every supported platform before MVP completion.

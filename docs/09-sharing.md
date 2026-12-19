# 09 - Sharing files and folders

Status: draft. Depends on ADR-0006 (key hierarchy) and ADR-0007 (strategy).

## Principles

1. Key wrapping is the only primitive for granting access (ADR-0006). A share never exposes the vault, the root secret, or other folders.
2. A recipient can only ever get what was explicitly granted, and only in the mode granted.
3. Every mode has honest limits stated in the UI (especially: revocation is forward-only, snapshots are copies).

## Mode 1: Snapshot bundle (MVP)

A self-contained encrypted package the sender exports and hands over out of band (email, drive, USB, whatever). The product creates the file; delivery is not our problem.

- Contents: chunk ciphertexts + manifest + the container key wrapped to a passphrase (Argon2id, high cost parameters) or to the recipient's public key when known.
- Import: the recipient's app verifies package integrity, unwraps the key, and materializes the folder into their vault as a normal (owned) copy.
- Semantics: a snapshot. No live updates, no revocation, duplicate storage on both sides. UI says so explicitly.

## Mode 2: Identity share, read-only (fast-follow)

For recipients who run the app.

1. Sender selects a folder. The folder's container key exists already (ADR-0006).
2. Sender obtains the recipient's identity public key and verifies it out-of-band once: QR code scan in person, or short fingerprint comparison over a trusted channel. This is the main MITM defense and must not be skippable for new contacts.
3. Sender wraps the container key for that public key, signs an invitation (share ID, folder manifest reference, expiry, read-only flag), and sends it over the normal transport.
4. Recipient's client pulls manifest and chunks from the sender's devices or home node, verifies signatures, unwraps, and materializes a read-only view kept in sync while the invitation is valid.
5. Revocation: sender removes the wrapped key and rotates the container key. The recipient keeps previously pulled data (forward-only revocation, stated in UI); further pulls fail.

Availability: the sender's home node makes shares reachable 24/7. Without one, the share is only updatable while a sender device is online.

## Deferred modes

- **Read-write shared folders**: multi-writer manifests, cross-user conflict rules, revocation under churn. Its own project; will reuse ADR-0006.
- **Public links**: needs a product decision on home nodes serving unauthenticated fetchers (rate limiting, abuse surface). Key-in-fragment design is ready if ever needed.
- **Proxy re-encryption**: rejected (ADR-0006).

## Security notes

- Passphrase mode is the weakest link: strength meter, high KDF cost, no weak-passphrase exports, and a nudge toward public-key mode whenever the recipient is known.
- Invitations are signed and carry an expiry; replays and downgrades are rejected.
- Sharing relationships are visible to transport-level observers (who shares with whom, volume); accepted for v1 and recorded in docs/01.
- The home node holding shared folders stores ciphertext it cannot read; its trust requirements are identical to any peer.

## Open questions

- Share granularity: folder-only, or single files too? (Files can be modeled as one-file folders for key purposes.)
- Versioning of shared folders: does the recipient get history?
- Contact management: local contact list vs directory service for identity key discovery.

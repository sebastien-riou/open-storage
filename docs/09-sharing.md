# 09 - Sharing files and folders

Status: draft. Depends on ADR-0006 (key hierarchy), ADR-0007 (strategy), and ADR-0013 (directory discovery and stable user identity).

## Principles

1. Key wrapping is the only primitive for granting access (ADR-0006). A share never exposes the vault, the root secret, or other folders.
2. Sharing wraps to the stable user identity public key (ADR-0013), not to a per-device key or the rotating root key.
3. A recipient can only ever get what was explicitly granted, and only in the mode granted.
4. Every mode has honest limits stated in the UI (especially: revocation is forward-only, snapshots are copies).

## Mode 1: Snapshot bundle (MVP)

A self-contained encrypted package the sender exports and hands over out of band (email, drive, USB, whatever). The product creates the file; delivery is not our problem.

- Contents: chunk ciphertexts + manifest + the container key wrapped to a passphrase (Argon2id, high cost parameters) or to the recipient's public key when known.
- Import: the recipient's app verifies package integrity, unwraps the key, and materializes the folder into their vault as a normal (owned) copy.
- Semantics: a snapshot. No live updates, no revocation, duplicate storage on both sides. UI says so explicitly.

## Mode 2: Identity share, read-only (fast-follow)

For recipients who run the app, including previously unknown users.

1. Sender selects a folder. The folder's container key exists already (ADR-0006).
2. Sender discovers the recipient through a directory server (ADR-0013) or a QR contact card. The directory record is signed by the recipient's stable user identity key.
3. Sender verifies the record signature and fingerprint. In-person verification remains optional for sensitive shares.
4. Sender wraps the folder container key for the recipient's user identity KEM public key, signs an invitation (share ID, folder manifest reference, expiry, read-only flag), and sends it over the normal transport.
5. Recipient's client pulls manifest and chunks from the sender's devices or home node, verifies signatures, unwraps, and materializes a read-only view kept in sync while the invitation is valid.
6. Revocation: sender removes the wrapped key and rotates the container key. The recipient keeps previously pulled data (forward-only revocation, stated in UI); further pulls fail. Removing a directory record does not erase copies already received.

Availability: the sender's home node makes shares reachable 24/7. Without one, the share is only updatable while a sender device is online.

## Deferred modes

- **Read-write shared folders**: multi-writer manifests, cross-user conflict rules, revocation under churn. Its own project; will reuse ADR-0006.
- **Public links**: needs a product decision on home nodes serving unauthenticated fetchers (rate limiting, abuse surface). Key-in-fragment design is ready if ever needed.
- **Proxy re-encryption**: rejected (ADR-0006).

## Security notes

- Passphrase mode is the weakest link: strength meter, high KDF cost, no weak-passphrase exports, and a nudge toward public-key mode whenever the recipient is known.
- Invitations are signed and carry an expiry; replays and downgrades are rejected.
- Directory operators can observe queries, handles, IP addresses, timing, and sharing relationships (ADR-0013). Signed records prevent undetected record forgery, but not censorship or stale records.
- Sharing relationships are visible to transport-level observers (who shares with whom, volume); accepted for v1 and recorded in docs/01.
- The home node holding shared folders stores ciphertext it cannot read; its trust requirements are identical to any peer.
- Stranger sharing defaults to read-only.

## Open questions

- Share granularity: folder-only, or single files too? (Files can be modeled as one-file folders for key purposes.)
- Versioning of shared folders: does the recipient get history?
- Directory query privacy and anonymous access (ADR-0013).
- Handle namespace and rotation/revocation UX for directory records.

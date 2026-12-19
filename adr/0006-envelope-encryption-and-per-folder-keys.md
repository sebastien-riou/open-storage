# ADR-0006: Envelope encryption with per-container keys; key wrapping is the only sharing primitive

Status: accepted

## Context

The product will share files and folders with other users. All data is encrypted client-side. If every chunk is encrypted under keys derived directly from the user's root secret, then any future sharing or revocation feature forces a full re-encryption of the vault, and revoking one recipient re-encrypts everything. This decision must be made before the store design freezes, even though sharing ships after sync.

## Decision

1. **Envelope encryption everywhere.** Every chunk is encrypted with its own random content key. Content keys are stored wrapped under the key of their container (a folder, or the vault root for unshared content). Container keys are wrapped under the parent container key, up to the root secret. Devices exchange wrapped keys, never raw keys.
2. **Containers are the unit of sharing.** Sharing a folder means wrapping that folder's container key for the recipient's public key. Nothing about the vault, other folders, or the root secret is exposed.
3. **Key wrapping is the ONLY primitive for granting access.** No proxy re-encryption (explicitly rejected: complexity and exotic libraries for no benefit when the owner can simply wrap a key), no convergent encryption, no cross-user dedup (privacy).
4. **Revocation is a metadata operation.** Removing a recipient and rotating the container key re-wraps the affected chunk content keys only; chunk ciphertexts are never re-encrypted. Recipients keep whatever they already pulled (access revocation is forward-only; this is documented, not hidden).

## Consequences

- Small per-chunk overhead: one wrapped key per chunk in the manifest (or a chunk key derived via HKDF from the container key when no independent revocation granularity is needed; trade-off to fix in the store spec).
- Every sharing mode ever added (identity share, bundles, links, read-write) becomes a key-wrapping policy question, not a crypto project.
- The store and manifest formats must carry wrapped-key structures from day one of implementation.

# ADR-0007: Sharing strategy: snapshot bundles at MVP, identity shares as fast-follow

Status: accepted

## Context

Sharing with users who do not have the app is a day-one requirement, with limited features accepted (snapshot rather than live sharing). App-to-app sharing is the primary long-term path. Public links and read-write co-editing are candidates but carry product and complexity costs (docs/09).

## Decision

1. **MVP includes snapshot bundles**: an encrypted, self-contained package (chunks + manifest + wrapped key) that the recipient imports. Key wrapped to a passphrase (Argon2id) by default, or to the recipient's public key when known. This satisfies day-one, non-app sharing with explicitly limited semantics: a copy, no revocation, no live updates. The UI must state this plainly.
2. **Identity share (read-only) is the first fast-follow** after sync: wrap the folder container key to the recipient's identity public key, signed invitation, recipient pulls manifest and chunks over the normal P2P transport from the sender's devices or home node. Revocation: drop the wrapped key and rotate the container key.
3. **Public links are deferred**, pending a product decision on whether users' home nodes should serve unauthenticated traffic.
4. **Read-write shared folders are deferred** to a later project: multi-writer manifests and cross-user conflict resolution are a distinct engineering effort.
5. **Proxy re-encryption is rejected** (see ADR-0006).

## Consequences

- MVP grows by one feature (bundle export/import), mostly UI and packaging over the existing store.
- Invitation key verification UX (QR / fingerprint comparison) must be designed for identity shares; weak verification is the main MITM risk.
- Metadata note: invitations reveal a sharing relationship to transport-level observers; accepted in v1 and recorded in docs/01.

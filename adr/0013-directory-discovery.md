# ADR-0013: Directory-based discovery with signed user identity records

Status: accepted

## Context

Sharing should not require friends or family to adopt the app or act as storage peers. Users want to share with strangers. The official website can list independent directory servers operated by power users or service providers. Sharing also needs a stable user identity that does not change when the root key rotates.

## Decision

1. **Stable user identity keypair.** A user identity keypair is generated at vault creation. Its public part remains stable; its private part is wrapped under the root key and distributed to the user's devices. Root rotation re-wraps the private part without changing the public identity. This clarifies the ADR-0010 key inventory: the recovery phrase derives the root and per-device keys, and restore unwraps the user identity private key from the vault.
2. **Discovery-only directories.** Independent directory servers may be listed on the official website. The app supports custom directories and querying multiple directories. A directory maps pseudonymous handles to signed identity records containing the handle, user identity public keys, algorithm identifiers, and fingerprint.
3. **No directory trust for data.** Directories never hold chunks, private keys, or container keys. A directory operator is not a storage provider unless it separately operates peers under ADR-0011.
4. **Signed records and verification.** Clients verify user signatures and display fingerprints. A directory operator cannot forge a record but can censor or serve stale records. Multiple directories and signed rotation or revocation notices mitigate this.
5. **Accepted metadata.** Directory operators may observe queries, handles, IP addresses, timing, and sharing relationships. The project does not have to operate a directory. Anonymous or relayed directory access can be considered later.
6. **Stranger sharing defaults.** Sharing with previously unknown users defaults to read-only. Direct signed invitations can still be used after discovery. Revocation remains forward-only; removing a directory record does not erase copies already received.

## Consequences

- Users can share without onboarding known contacts.
- A directory interoperability specification is needed: record format, signature verification, handle namespace, rotation, revocation, and query privacy.
- Directory operators become metadata adversaries in docs/01. Provider-mediated discovery remains possible with the same metadata caveats.
- docs/03 records the stable user identity key and the adjusted recovery flow.

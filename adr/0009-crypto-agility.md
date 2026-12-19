# ADR-0009: Crypto-agility as a format and process requirement

Status: accepted

## Context

ADR-0008 fixes today's best answer (hybrid X25519+ML-KEM-768, Ed25519+ML-DSA-65). It will not be the best answer forever: FN-DSA standardization, ML-DSA parameter changes, ANSSI/BSI guidance updates, or a cryptanalytic result will each demand algorithm changes in a product whose data must stay readable for decades. Agility must therefore be designed into the formats and the process now.

## Decision

1. **Every serialized cryptographic structure carries explicit algorithm identifiers**: every wrapped key, every signature, every handshake transcript names its exact suite (e.g. an enum: HYBRID_X25519_MLKEM768_AES256GCM). No implied algorithms anywhere, including "v1 default".
2. **Formats are size-agnostic and multi-slot**: key slots, signature slots, and wrapped-key lists are length-prefixed and repeatable. Adding a second signature scheme or migrating a key never changes the grammar, only the contents.
3. **Containers version their own crypto.** Each container (folder) records the suite used for its wrapped keys. Re-wrapping under a new suite is a metadata operation (ADR-0006), so per-container algorithm rotation without data re-encryption is a supported path, not an emergency hack.
4. **A single crypto abstraction layer** mediates all primitives: the application never calls "ML-KEM" directly, it calls "the negotiated KEM suite". Suites are selected at handshake/serialization time from the identifiers present.
5. **Suite negotiation with strict floors**: peers agree on the newest mutually supported suite; a minimum suite floor ships with each app release and only moves forward, so downgrades are rejected.
6. **Rotation procedure is documented and tested**: ADR-0010-style runbooks for (a) rotating a compromised device's keys, (b) migrating a container to a new suite, (c) deprecating a suite globally (announced in release notes, removed two major versions later, data migratable on demand).
7. **Process**: an internal crypto inventory (where each primitive is used) is kept up to date in docs/, official guidance (ANSSI, BSI, NIST) is re-checked at every major release, and releases ship with the relevant FIPS/ACVP test vectors passing in CI.
8. **Independent audit before v1 GA**, and re-audit on any change to the abstraction layer's interface.

## Consequences

- Slightly larger headers and more serialization discipline from day one; cheap compared to any retrofit.
- The product can follow ANSSI/BSI guidance changes by adding a suite identifier and a rotation runbook, without breaking existing vaults.
- CI must include known-answer tests per supported suite; the crypto layer's test matrix grows with each suite added.

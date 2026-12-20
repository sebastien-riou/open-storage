# ADR-0019: Provisional LeanCrypto integration choice for S2

Status: parked (provisional; no production library selected)

## Context

ADR-0009 requires a single crypto abstraction layer so implementations can be swapped without changing application code. Spike S2 evaluated platform builds, licenses, exact hybrid interoperability, and footprints, and is now parked at Sebastien's request.

The immediate goal is the easiest single-library integration for the shared cross-platform app and Linux/ARM home-node target, not a production-grade library comparison yet. Other candidates remain in the S2 matrix.

## Decision

Use LeanCrypto as the provisional integration target for the S2 harness and the shared crypto adapter. Its build options expose ML-KEM-768, ML-DSA-65, X25519, Ed25519, Kyber-X25519, Dilithium-ED25519, and AES-GCM, with desktop and embedded targets and minimal dependencies.

This is not a production adoption decision. The ADR-0009 abstraction must hide implementation and suite differences so a later library can be substituted.

## Consequences

- S2 starts with a minimal LeanCrypto integration harness instead of further candidate ranking.
- S2 crypto-library work is parked at Sebastien's request; this ADR does not select a production backend.
- The smoke harness is assumed successful for planning at Sebastien's request; it has not been executed in the development sandbox.
- Exact ADR-0008 hybrid constructions, mobile packaging, license scope, FIPS/ACVP scope, and footprint remain verification items.
- AES-256-GCM is the only required symmetric suite for v1; XChaCha20-Poly1305 is dropped under ADR-0016.
- Production adoption still requires the S2 acceptance criteria and an independent audit before v1 GA. A later production choice that changes the implementation requires a new ADR that supersedes this one.

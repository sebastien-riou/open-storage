# ADR-0019: Provisional LeanCrypto integration choice for S2

Status: accepted (provisional; S2 feasibility only)

## Context

ADR-0009 requires a single crypto abstraction layer so implementations can be swapped without changing application code. Spike S2 is still evaluating platform builds, licenses, exact hybrid interoperability, XChaCha20-Poly1305, and footprints.

The immediate goal is the easiest single-library integration for the shared cross-platform app and Linux/ARM home-node target, not a production-grade library comparison yet. Other candidates remain in the S2 matrix.

## Decision

Use LeanCrypto as the provisional integration target for the S2 harness and the shared crypto adapter. Its build options expose ML-KEM-768, ML-DSA-65, X25519, Ed25519, Kyber-X25519, Dilithium-ED25519, AES-GCM, and ChaCha20-Poly1305, with desktop and embedded targets and minimal dependencies.

This is not a production adoption decision. The ADR-0009 abstraction must hide implementation and suite differences so a later library can be substituted.

## Consequences

- S2 starts with a minimal LeanCrypto integration harness instead of further candidate ranking.
- Exact ADR-0008 hybrid constructions, mobile packaging, license scope, FIPS/ACVP scope, and footprint remain verification items.
- Source review found that LeanCrypto's ChaCha20-Poly1305 API accepts only 8- or 12-byte nonces; XChaCha20-Poly1305 with a 24-byte nonce is not covered by the reviewed implementation. The ADR-0016 alternative therefore remains a gap for this backend and may require a second implementation behind ADR-0009.
- Production adoption still requires the S2 acceptance criteria and an independent audit before v1 GA. A later production choice that changes the implementation requires a new ADR that supersedes this one.

# ADR-0016: AES-256-GCM as the default chunk encryption suite

Status: accepted

## Context

ADR-0015 selected XChaCha20-Poly1305 as the default symmetric suite. AES-256-GCM is now requested as the default, with XChaCha20-Poly1305 retained as an alternative suite identifier.

## Decision

1. **AES-256-GCM with 256-bit keys is the default chunk encryption suite** for store format version 1.
2. **XChaCha20-Poly1305 remains supported** as an alternative suite identifier for platforms or use cases where it is preferred.
3. Each chunk uses a fresh random 256-bit content key. Nonce uniqueness is required per content key; a content key must never be reused with the same nonce. Re-encryption uses a fresh content key or a fresh nonce.
4. Key wrapping, signatures, chunk identifiers, and the fixed-size chunking decision are unchanged.
5. This ADR supersedes only the default-suite clause of ADR-0015. The rest of ADR-0015 remains in force.

## Consequences

- Spike S2 must validate AES-256-GCM library and hardware support on all five platforms and on low-footprint ARM home nodes.
- Suite negotiation and explicit algorithm identifiers remain mandatory; a platform without AES-256-GCM support can use the alternative suite through a new format decision.
- Chunk encryption suite changes still require re-encryption and a new ADR; key-wrapping and signature suite rotation remain metadata operations.

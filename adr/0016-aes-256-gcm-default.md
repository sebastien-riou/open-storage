# ADR-0016: AES-256-GCM as the chunk encryption suite

Status: accepted

## Context

ADR-0015 originally selected XChaCha20-Poly1305. Sebastien confirmed on 2026-12-20 that XChaCha20-Poly1305 is dropped and AES-256-GCM is sufficient for v1.

## Decision

1. **AES-256-GCM with 256-bit keys is the chunk encryption suite** for store format version 1.
2. **XChaCha20-Poly1305 is dropped** and is not a supported suite identifier for store format version 1.
3. Each chunk uses a fresh random 256-bit content key. Nonce uniqueness is required per content key; a content key must never be reused with the same nonce. Re-encryption uses a fresh content key or a fresh nonce.
4. Key wrapping, signatures, chunk identifiers, and the fixed-size chunking decision are unchanged.
5. This ADR supersedes the symmetric-suite clauses of ADR-0015 and the alternative-suite wording in ADR-0008. The rest of ADR-0015 remains in force.

## Consequences

- Spike S2 must validate AES-256-GCM library and hardware support on all five platforms and on low-footprint ARM home nodes.
- Suite negotiation and explicit algorithm identifiers remain mandatory; any future symmetric alternative requires a new format decision and ADR.
- Chunk encryption suite changes still require re-encryption and a new ADR; key-wrapping and signature suite rotation remain metadata operations.

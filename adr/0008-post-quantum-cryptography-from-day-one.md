# ADR-0008: Post-quantum cryptography from day one, hybrid schemes per EU guidance

Status: accepted

## Context

Encrypted-at-rest data in this product has a confidentiality lifetime measured in decades, so "harvest now, decrypt later" applies from the first release. Retrofitting PQC after the store format freezes would be a migration project. Official guidance:

- **NIST (US)**: FIPS 203 (ML-KEM, key establishment), FIPS 204 (ML-DSA, signatures) and FIPS 205 (SLH-DSA, hash-based signatures) are final (August 2024). FN-DSA (Falcon) is forthcoming. Hybrids are permitted, treated as a transition step.
- **ANSSI (France) and BSI (Germany)**: recommend post-quantum schemes only in combination with a classical scheme (hybrid) during the transition; ANSSI deliberately publishes no closed algorithm list.
- **US CNSA 2.0**: pure PQC (ML-KEM-1024, ML-DSA-87) for national security systems; stricter and not our target, but a useful upper bound.
- **EU NIS Cooperation Group roadmap**: migration of high-risk systems first, with concrete milestones in the 2028-2035 range.

The product's audience is in France/EU; ANSSI and BSI guidance is therefore the primary reference, with NIST standards as the algorithm source.

## Decision

1. **Hybrid everywhere asymmetric, from day one.** Every asymmetric operation combines a classical primitive and a PQC primitive such that security holds if either one survives:
   - Key establishment and transport: **X25519 + ML-KEM-768** (the combination IANA standardized for TLS 1.3 as X25519MLKEM768; same pattern as Signal's PQXDH).
   - Signatures (device keys, manifests, invitations): **Ed25519 + ML-DSA-65** dual signatures. Verification requires both; the classical signature protects against a future ML-DSA break, the ML-DSA signature against a quantum break of Ed25519.
   - Long-lived root and code-signing contexts: consider **SLH-DSA** (FIPS 205) for its conservative design, accepting large signatures; decide per use in the store spec.
2. **Data at rest stays symmetric**: AES-256-GCM with 256-bit keys. XChaCha20-Poly1305 is dropped for v1 (ADR-0016). AES-256-GCM is quantum-resistant at that key size (Grover's algorithm only halves effective strength); no change needed, no asymmetric crypto in the data path.
3. **Key hierarchy is PQC-aware from day one** (with ADR-0006): per-device keypairs are hybrid (X25519+ML-KEM-768 for KEM, Ed25519+ML-DSA-65 for signing); sharing wraps container keys to a hybrid recipient KEM public key; the recovery phrase seeds the full hybrid key tree.
4. **Size and performance budgets are accepted up front**: ML-DSA-65 signatures (~3.3 KB) and public keys (~2 KB) will bloat manifests and invitations versus Ed25519 (64 B). Manifest formats are designed for multi-kilobyte signatures; chunk sizes are large enough that per-chunk signing is avoided (chunks are MAC'd, only manifests are signed).

## Consequences

- No retro-PQC migration will ever be needed for data written by v1.
- Larger signatures/keys: manifests, invitations, and contact cards grow; protocols must parse them as variable-length, never fixed-size.
- Library choice (spike S2) must cover hybrid suites on all five platforms plus low-footprint ARM (home node): liboqs/PQClean bindings, RustCrypto ml-kem/ml-dsa, Go crypto/mlkem are candidates; libsodium alone is insufficient (no PQC).
- ANSSI/BSI/NIST guidance must be re-checked at each major release; the agility plan in ADR-0009 makes that a routine operation, not a rewrite.

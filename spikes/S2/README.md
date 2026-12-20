# Spike S2: crypto library coverage and platform feasibility

Status: in progress. LeanCrypto is the provisional integration target for the S2 harness (ADR-0019), behind the ADR-0009 crypto abstraction. Official-source review completed on 2026-12-20. A throwaway harness is present under `harness/`, but it has not been executed because the development sandbox lacks a C toolchain and network access. Platform builds, mobile packaging, license review, and benchmarks are pending. No production library is selected yet.

## Question

Which crypto library or combination covers hybrid PQC (ML-KEM/ML-DSA) and AES-256-GCM, with XChaCha20-Poly1305 as alternative, on iOS, Android, Linux, Windows, macOS, and low-footprint Linux/ARM for the home node?

## Requirements

From ADR-0008, ADR-0009, ADR-0015, ADR-0016, and ADR-0005:

- Establishment: X25519 + ML-KEM-768 hybrid KEM.
- Signatures: Ed25519 + ML-DSA-65 hybrid signatures; SLH-DSA remains a possible root/code-signing alternative.
- Data at rest: AES-256-GCM default; XChaCha20-Poly1305 alternative.
- Crypto-agility: algorithm identifiers, versioned formats, negotiation floors, and suite rotation without re-encrypting all data.
- Platform constraints: official apps on five platforms plus a headless Linux/ARM home node; measure binary size, RAM, CPU, and latency.
- License, maintenance, audit or validation status, and mobile packaging are adoption criteria.

## Initial findings

No single candidate has been proven to satisfy every requirement.

- AWS-LC is a strong integrated candidate: it supports ML-KEM and ML-DSA and has FIPS validation history. Mobile packaging, license scope, and the exact hybrid constructions still need tests.
- LeanCrypto is the provisional S2 integration target: its build options cover the required PQC and classical primitives, including Kyber-X25519 and Dilithium-ED25519, plus AES-GCM and ChaCha20-Poly1305. It also documents broad desktop and embedded targets plus ACVP testing; exact hybrid interoperability, mobile packaging, FIPS scope, and mixed license notices still need verification. Source review found that its ChaCha20-Poly1305 API accepts only 8- or 12-byte nonces, so XChaCha20-Poly1305 remains a gap for this backend. See ADR-0019.
- PQCodePackage mlkem-native and mldsa-native are strong high-assurance C90 primitive candidates with formal verification efforts and ACVP/Wycheproof testing. They still need classical and symmetric composition plus mobile packaging.
- libsodium 1.0.22 adds X-Wing, a hybrid X25519 + ML-KEM-768 KEM. It covers classical and symmetric primitives, but its roadmap still lists ML-DSA as in progress, so it cannot provide the current ML-DSA-65 signature requirement alone.
- OpenSSL 3.5+ provides ML-KEM and ML-DSA in its default and FIPS providers. It is a strong desktop/server candidate; mobile packaging remains unverified.
- Go 1.27+ provides crypto/mlkem and crypto/mldsa. It is a strong home-node candidate; mobile app integration remains unverified.
- RustCrypto ml-kem and ml-dsa provide pure Rust implementations and useful crypto-agility properties, but both crates explicitly warn that they have never been independently audited.
- liboqs has broad algorithm coverage but explicitly does not recommend relying on it in production or to protect sensitive data.
- PQClean was retired and archived as read-only in August 2026. It should not be a new production dependency.
- wolfSSL/wolfCrypt has broad PQC and embedded/ARM support, but GPLv3/commercial licensing requires review and the Ed25519 + ML-DSA composition must be verified.

## Candidate matrix

See [candidate_matrix.csv](candidate_matrix.csv). Values marked verify require a source or build test before adoption. [ADR-0019](../../adr/0019-provisional-leancrypto-integration.md) records the provisional LeanCrypto integration choice; it is not a production adoption decision.

## Integration harness

See [harness/README.md](harness/README.md) for the throwaway LeanCrypto smoke test and pinned build script. The harness covers direct ML-KEM-768 and ML-DSA-65 round trips, LeanCrypto's X25519 + ML-KEM-768 and Ed25519 + ML-DSA-65 hybrids, AES-256-GCM, and standard ChaCha20-Poly1305. It is a direct-API feasibility check, not the ADR-0009 production abstraction or an ADR-0008 conformance test. It has not been executed in the development sandbox; a Linux host with Git, Meson/Ninja, and a C compiler is required.

## Test plan

1. Run the minimal LeanCrypto test harness on Linux x86_64 and Linux aarch64 first, behind the ADR-0009 crypto abstraction.
2. Verify FIPS 203 and FIPS 204 known-answer tests and cross-implementation interoperability for ML-KEM-768 and ML-DSA-65.
3. Implement the exact hybrid constructions from ADR-0008 and test negative cases: wrong context, tampered ciphertext, invalid signatures, and key-seed round trips.
4. Test AES-256-GCM and XChaCha20-Poly1305 vectors and the nonce-uniqueness requirements from ADR-0015. The reviewed LeanCrypto implementation supports only 8- and 12-byte ChaCha20-Poly1305 nonces, so the XChaCha20-Poly1305 alternative needs another backend or a separate implementation behind ADR-0009.
5. Build mobile artifacts for iOS and Android; record binary size, memory, startup cost, and packaging constraints.
6. Build Windows and macOS artifacts and test provider or API integration.
7. Measure home-node footprint on constrained Linux/ARM. Feed detailed performance results to S7 rather than treating S2 as a benchmark.
8. Review licenses, maintenance, audit or validation scope, and supply-chain implications before proposing a production ADR.

## Acceptance criteria

S2 can be marked completed when the selected integration has a documented pass/fail result for algorithm coverage, all target platforms, license, and footprint, and a production recommendation is recorded in a follow-up ADR. If no single library passes, document a per-platform combination behind the crypto abstraction required by ADR-0009.

## Sources

- [liboqs](https://open-quantum-safe.github.io/liboqs/)
- [PQClean retirement notice](https://github.com/pqclean/PQClean)
- [PQCodePackage mlkem-native](https://github.com/pq-code-package/mlkem-native)
- [PQCodePackage mldsa-native](https://github.com/pq-code-package/mldsa-native)
- [AWS-LC PQC documentation](https://github.com/aws/aws-lc/blob/main/crypto/fipsmodule/PQREADME.md)
- [AWS post-quantum cryptography](https://aws.amazon.com/security/post-quantum-cryptography/)
- [LeanCrypto repository](https://github.com/smuellerDD/leancrypto), [build options](https://github.com/smuellerDD/leancrypto/blob/master/meson_options.txt), and [FIPS notes](https://github.com/smuellerDD/leancrypto/blob/master/README.fips.md)
- [LeanCrypto license and third-party notices](https://github.com/smuellerDD/leancrypto/blob/master/LICENSE), [BSD license](https://github.com/smuellerDD/leancrypto/blob/master/LICENSE.bsd), and [GPLv2 license](https://github.com/smuellerDD/leancrypto/blob/master/LICENSE.gplv2)
- [LeanCrypto ChaCha20-Poly1305 implementation](https://github.com/smuellerDD/leancrypto/blob/master/aead/src/chacha20poly1305.c) and [AEAD API](https://github.com/smuellerDD/leancrypto/blob/master/aead/api/lc_aead.h)
- [OpenSSL ML-KEM](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-KEM/) and [OpenSSL ML-DSA](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-DSA/)
- [Go 1.24 ML-KEM](https://go.dev/doc/go1.24) and [Go 1.27 ML-DSA](https://go.dev/doc/go1.27)
- [RustCrypto ml-kem](https://docs.rs/ml-kem/latest/ml_kem/) and [RustCrypto ml-dsa](https://docs.rs/ml-dsa/)
- [libsodium key encapsulation](https://doc.libsodium.org/doc/public-key_cryptography/key_encapsulation), [roadmap](https://doc.libsodium.org/roadmap), and [1.0.22 release](https://github.com/jedisct1/libsodium/releases/tag/1.0.22-RELEASE)
- [wolfCrypt post-quantum](https://www.wolfssl.com/products/wolfcrypt-post-quantum/) and [wolfSSL license](https://www.wolfssl.com/license/)

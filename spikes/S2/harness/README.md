# S2 LeanCrypto smoke harness

Status: added on 2026-12-20. At Sebastien's request, the smoke test is assumed successful for planning; it was not executed in the development sandbox. That sandbox has no C toolchain, Meson/Ninja, Git, or general network access. Run this on a Linux host with `git`, `meson`, `ninja`, `bash`, and a C compiler when execution is available.

```sh
spikes/S2/harness/run.sh
```

The script clones LeanCrypto, checks out commit `3184e78d1a50a6d4763c49348877fc3ea47bfb95`, builds and installs it with Meson under `.s2-work/`, compiles `leancrypto_smoke.c`, and runs the resulting binary. Set `S2_WORKDIR` or `CC` to override the work directory or compiler.

The smoke test covers:

- ML-KEM-768 key generation, encapsulation, decapsulation, and shared-secret agreement.
- LeanCrypto's X25519 + ML-KEM-768 hybrid KEM round trip.
- ML-DSA-65 signing, verification, and modified-message rejection.
- LeanCrypto's Ed25519 + ML-DSA-65 hybrid signature round trip and modified-message rejection.
- AES-256-GCM encryption/decryption and tampered-tag rejection.
- Supplementary standard ChaCha20-Poly1305 with a 12-byte nonce; not a required v1 store suite.

Limitations:

- This is a direct-API feasibility smoke test, not the ADR-0009 production abstraction and not an ADR-0008 conformance test.
- It does not replace FIPS 203/204 known-answer tests, ACVP/Wycheproof testing, or cross-implementation interoperability.
- XChaCha20-Poly1305 is dropped under ADR-0016; AES-256-GCM is the only required symmetric suite for v1.
- Mobile packaging, Windows/macOS builds, license review, FIPS scope, and footprint measurements remain pending.

# Feasibility spikes

Throwaway experiments to answer design questions. Spike code is never promoted to production (ADR-0002). Each spike gets a short README here: question, method, result, decision affected.

## Candidate spikes

| # | Question | Affects |
|---|---|---|
| S1 | Can we get reliable background sync on iOS/Android within OS limits? | docs/04 |
| S2 | Which crypto library covers hybrid PQC (ML-KEM/ML-DSA) on all five platforms AND low-footprint Linux/ARM for the home node? (liboqs, PQClean bindings, RustCrypto, Go crypto/mlkem; libsodium is insufficient alone) | docs/03, ADR-0008, ADR-0005 |
| S3 | Chunk store throughput: content-defined vs fixed-size chunking on real file sets | docs/02 |
| S4 | NAT traversal success rate hole-punching vs relay dependency | docs/02, 05 |
| S5 | PDP scheme overhead: MAC-based spot checks vs Merkle-only, cost per GB verified | docs/06 |
| S6 | Home node footprint: can the agent run well inside Freebox VM/Docker constraints (RAM-limited) and on a Raspberry Pi? Measure idle RAM, CPU, disk I/O. | ADR-0005, docs/02 |
| S7 | Hybrid PQC performance and size impact: ML-KEM-768 handshake latency on phone/box hardware; ML-DSA-65 manifest bloat on a 10k-file folder; recovery-phrase derivation time for the hybrid key tree | ADR-0008, docs/03 |

# Feasibility spikes

Throwaway experiments to answer design questions. Spike code is never promoted to production (ADR-0002). Each spike gets a short README here: question, method, result, decision affected.

## Candidate spikes

| # | Question | Affects |
|---|---|---|
| S1 | Can we get reliable background sync on iOS/Android within OS limits? | docs/04 |
| S2 | Which crypto library covers hybrid PQC (ML-KEM/ML-DSA) and AES-256-GCM, with XChaCha20-Poly1305 as alternative, on all five platforms AND low-footprint Linux/ARM for the home node? (liboqs, PQClean bindings, RustCrypto, Go crypto/mlkem; libsodium is insufficient alone) | docs/03, ADR-0008, ADR-0015, ADR-0016, ADR-0005 |
| S3 | Fixed 4 MiB chunk benchmark vs content-defined alternative: throughput, manifest overhead, insertion behavior, and on-demand latency | ADR-0015, docs/02 |
| S4 | NAT traversal success rate hole-punching vs relay dependency | docs/02, 05 |
| S5 | Completed: durability model and integrity-check overhead. See [S5](S5/README.md). ADR-0018 sets the default remote replication factor to 4; challenge and shard parameters remain planning guidance. | docs/06, ADR-0014, ADR-0018, docs/11 |
| S6 | Home node footprint: can the agent run well inside Freebox VM/Docker constraints (RAM-limited) and on a Raspberry Pi? Measure idle RAM, CPU, disk I/O. | ADR-0005, docs/02 |
| S7 | Hybrid PQC performance and size impact: ML-KEM-768 handshake latency on phone/box hardware; ML-DSA-65 manifest bloat on a 10k-file folder; recovery-phrase derivation time for the hybrid key tree | ADR-0008, docs/03 |
| S8 | Conflict-resolution validation: hybrid logical clock skew, concurrent edits, delete/edit cases, folder conflicts, and online-only cached versions | ADR-0017, docs/04 |


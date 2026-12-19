# Feasibility spikes

Throwaway experiments to answer design questions. Spike code is never promoted to production (ADR-0002). Each spike gets a short README here: question, method, result, decision affected.

## Candidate spikes

| # | Question | Affects |
|---|---|---|
| S1 | Can we get reliable background sync on iOS/Android within OS limits? | docs/04 |
| S2 | Which crypto library (libsodium vs platform keystore interplay) covers all five platforms? | docs/03 |
| S3 | Chunk store throughput: content-defined vs fixed-size chunking on real file sets | docs/02 |
| S4 | NAT traversal success rate hole-punching vs relay dependency | docs/02, 05 |
| S5 | PDP scheme overhead: MAC-based spot checks vs Merkle-only, cost per GB verified | docs/06 |

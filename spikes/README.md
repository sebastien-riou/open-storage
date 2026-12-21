# Feasibility spikes

Throwaway experiments to answer design questions. Spike code is never promoted to production (ADR-0002). Each spike gets a short README here: question, method, result, decision affected.

## Candidate spikes

| # | Question | Affects |
|---|---|---|
| S1 | In progress: system-visible mobile storage provider, on-demand reads and writes, and external-editor integration without continuous background sync. See [S1](S1/README.md). Provider and device validation are pending. | docs/04, ADR-0012, ADR-0021 |
| S2 | Parked at Sebastien's request: crypto library selection and LeanCrypto integration. The throwaway harness is assumed successful for planning only and was not executed; no production library is selected. See [S2](S2/README.md). | docs/03, ADR-0008, ADR-0009, ADR-0015, ADR-0016, ADR-0005 |
| S3 | Completed limited benchmark: fixed 4 MiB remains provisional; CDC insertion results are mixed and the throwaway Python throughput comparison is not decision-grade. See [S3](S3/README.md). No ADR change; S6 is the recommended next spike. | ADR-0015, docs/02 |
| S4 | NAT traversal success rate hole-punching vs relay dependency | docs/02, 05 |
| S5 | Completed: durability model and integrity-check overhead. See [S5](S5/README.md). ADR-0018 sets the default remote replication factor to 4; challenge and shard parameters remain planning guidance. | docs/06, ADR-0014, ADR-0018, docs/11 |
| S6 | In progress: local idle, chunk I/O, and lifecycle prototype baselines completed, including a 512 MiB address-space case and provisional acceptance criteria; ADR-0020 sets the Raspberry Pi 3 Model B planning minimum, while product-agent, Freebox, and Raspberry Pi validation remain pending. See [S6](S6/README.md). | ADR-0005, ADR-0020, docs/02 |
| S7 | Hybrid PQC performance and size impact: ML-KEM-768 handshake latency on phone/box hardware; ML-DSA-65 manifest bloat on a 10k-file folder; recovery-phrase derivation time for the hybrid key tree | ADR-0008, docs/03 |
| S8 | Completed limited throwaway model: 13 scenario rows passed, 3 are intentional review cases, and 200 randomized trials passed. See [S8](S8/README.md). Review decisions are recorded in ADR-0021, superseding ADR-0017. | ADR-0021, docs/04 |
| S9 | Completed: correlated failure-domain CTMC. Distinct domains reproduce S5; paired domains can invalidate the total-5 default under planning assumptions. See [S9](S9/README.md). | ADR-0018, ADR-0022, docs/11, docs/12 |
| S10 | Completed limited throwaway model: 180 scenario rows plus analytical and Monte Carlo checks. Shared-domain correlation can make the independent-chunk formula overestimate no-repair vault loss; it is not a guaranteed bound. See [S10](S10/README.md). | ADR-0018, ADR-0022, docs/11, docs/12 |
| S11 | Completed limited throwaway model: 270 stress scenarios plus S9/S10 validation and convergence checks. Shared initial domains usually reduced vault loss versus independent chunks in this model; no significant increase was observed. See [S11](S11/README.md). | ADR-0018, ADR-0022, docs/11, docs/12 |

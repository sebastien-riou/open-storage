# Spike S3: fixed 4 MiB chunks vs content-defined chunking

Status: completed throwaway benchmark on 2026-12-20, with limited scope. ADR-0015 is unchanged. This is not production code and does not validate mobile devices or network behavior.

## Question

Does the provisional fixed 4 MiB plaintext chunk size remain reasonable compared with content-defined chunking (CDC), considering throughput, manifest overhead, insertion behavior, and on-demand latency?

## Method

- **Fixed chunking:** 4 MiB chunks, with a short final chunk and no padding, matching the provisional ADR-0015 format.
- **CDC:** a throwaway Gear-hash implementation with a 1 MiB minimum, approximately 4 MiB target, 8 MiB maximum, and 22 mask bits. It is not a production FastCDC implementation.
- **Real-file sample:** 10 local Linux binaries and text files, totaling 25,925,996 bytes (24.72 MiB). Paths and SHA-256 hashes are recorded in [corpus.csv](results/corpus.csv). This is an environment-specific sample, not a representative user-data corpus.
- **Controlled cases:** deterministic random, varied-text, and repetitive-text inputs of 12 MiB + 123 bytes. Each receives a 256 KiB + 17 byte insertion at the start, middle, and end.
- **Manifest planning model:** 48 fixed field bytes + wrapped-key bytes + 8 algorithm-ID bytes. The baseline wrapped key is 64 bytes, giving 120 bytes per entry. This is a sensitivity model, not an ADR byte-layout decision.
- **Latency planning model:** sequential requests, `chunk count * RTT + file bytes / bandwidth`. Scenarios are LAN (1 ms, 100 MiB/s), WAN (50 ms, 10 MiB/s), and mobile (100 ms, 5 MiB/s). They are not measurements.

## Results

### Chunk counts and manifest overhead

For the real-file sample, fixed chunking produced 12 chunks and CDC produced 11. Most sample files are smaller than 4 MiB, so this sample is weak for throughput and large-file conclusions.

| Algorithm | Chunks | Baseline manifest entry bytes | Modeled overhead |
|---|---:|---:|---:|
| Fixed 4 MiB | 12 | 1,440 | 0.00555% |
| Gear CDC | 11 | 1,320 | 0.00509% |

The controlled 12 MiB cases show why the aggregate can hide important differences:

| Input | Fixed chunks | CDC chunks | Fixed manifest overhead | CDC manifest overhead |
|---|---:|---:|---:|---:|
| Random | 4 | 4 | 0.00381% | 0.00381% |
| Varied text | 4 | 6 | 0.00381% | 0.00572% |
| Repetitive text | 4 | 2 | 0.00381% | 0.00191% |

The CDC target is only approximate. The repetitive-text case reached the 8 MiB maximum, while the varied-text case produced six chunks. See [synthetic_chunk_stats.csv](results/synthetic_chunk_stats.csv) and [synthetic_manifest_overhead.csv](results/synthetic_manifest_overhead.csv).

Manifest sensitivity for the real-file sample, using the same planning model:

| Wrapped-key bytes | Modeled entry bytes | Fixed overhead | CDC overhead |
|---:|---:|---:|---:|
| 64 | 120 | 0.00555% | 0.00509% |
| 128 | 184 | 0.00852% | 0.00781% |
| 1,088 | 1,144 | 0.05295% | 0.04854% |

These percentages exclude manifest encryption, signatures, and fields not included in the planning model. They show that chunk count is not a major manifest cost at these sizes, but they do not validate the final manifest format.

### Insertion behavior

The model reuses an unchanged plaintext chunk only when its old blob is retained. New chunks receive fresh ciphertext. It does not assume cross-file deduplication, which random per-chunk encryption prevents.

Mean modeled reupload bytes across the three input types:

| Insertion position | Fixed 4 MiB | Gear CDC |
|---|---:|---:|
| Start | 100.00% | 56.59% |
| Middle | 67.35% | 49.32% |
| End | 2.04% | 21.33% |

The average hides substantial case dependence:

- Random input: CDC reupload was 28.53% at start, 28.59% in the middle, and 25.13% at the end.
- Varied text: CDC reupload was 41.25% at start, 19.37% in the middle, and 4.18% at the end.
- Repetitive text: CDC reupload was 100% at start and middle, and 34.69% at the end.

Fixed chunking is particularly favorable for append-only edits because only the final chunk changes. CDC can improve locality for some middle or start insertions, but it is not uniformly better and can perform badly on repetitive data or appends. Full accounting is in [insertion_results.csv](results/insertion_results.csv).

### On-demand latency model

For one 12 MiB file, the sequential-request model gives:

| Scenario | Fixed, 4 chunks | CDC random, 4 chunks | CDC varied text, 6 chunks | CDC repetitive text, 2 chunks |
|---|---:|---:|---:|---:|
| LAN | 0.124 s | 0.124 s | 0.126 s | 0.122 s |
| WAN | 1.400 s | 1.400 s | 1.500 s | 1.300 s |
| Mobile | 2.800 s | 2.800 s | 3.000 s | 2.600 s |

The difference is primarily the modeled request count. The model excludes manifest fetches, encryption, transport overhead, parallel requests, and actual network conditions. See [synthetic_latency_model.csv](results/synthetic_latency_model.csv).

### Throughput caveat

The throwaway Python implementations measured approximately 7.21 MiB/s weighted throughput for Gear CDC and 9,979 MiB/s for fixed chunking. These numbers are **not comparable algorithm benchmarks**: fixed chunking uses C-level slicing, while CDC uses a per-byte Python loop, and the fixed timing is too small for a robust measurement. The raw timings are in [throughput_summary.csv](results/throughput_summary.csv). No production throughput conclusion is drawn.

## Validation

All 13 rows in [validation.csv](results/validation.csv) passed. Assertions also checked reconstruction, fixed-chunk boundaries and counts, CDC size bounds, empty and exact-boundary inputs, and insertion accounting. The benchmark does not include disk I/O, AES-GCM, key wrapping, manifest encryption or signatures, or network transport.

## Decision and next step

Keep fixed 4 MiB chunking provisional under ADR-0015. This spike does not justify changing the format: manifest overhead is small in the modeled cases, fixed chunking has predictable boundaries and excellent append behavior, and the CDC results are mixed and implementation-limited.

Recommended next spike: **S6, home-node footprint**, measuring idle RAM, CPU, and disk I/O under the target container constraints. If insertion locality becomes a priority, define **S3b** with an optimized or normalized CDC implementation, a larger representative corpus, and a model that includes the actual encrypted chunk and manifest formats before reconsidering ADR-0015.

## Reproduce

Run `python analysis.py` from this directory. The script writes CSV and JSON outputs under `results/`. The real-file paths are environment-specific and can be edited in `REAL_FILES`; the synthetic cases are deterministic.

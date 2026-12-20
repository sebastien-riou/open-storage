# Spike S6: home-node footprint

Status: in progress. A local throwaway harness baseline was completed on 2026-12-20. The actual home-node agent and target hardware have not been validated. ADR-0005 is unchanged.

## Question

Can the headless home-node agent run comfortably inside Freebox VM/Docker constraints and on Raspberry Pi class hardware? Measure idle RAM, CPU, and disk I/O, then establish a hardware floor.

ADR-0005 requires one portable Docker image and Linux package/binary, ARM-friendly operation, and testing on at least one real Freebox before beta. The word "comfortably" still needs an agreed numerical resource budget; this spike does not invent a pass threshold.

## Local baseline

### Environment

- x86_64 KVM sandbox, Linux 6.18.62, Python 3.12.14.
- 2 logical CPUs; cgroup CPU quota is `100000 100000`, equivalent to one CPU.
- `/proc/meminfo` reports 3,195,624 KiB (about 3.05 GiB); cgroup `memory.max` is 1,090,519,040 bytes (about 1.02 GiB).
- The benchmark workspace is on `fuse.rclone`, not a target SD card, USB disk, or Freebox filesystem.

### Idle process harness

Each case sampled a sleeping Python child for approximately 5 seconds. RSS is in KiB. CPU showed zero scheduler ticks; with a 100 Hz tick counter and a 5 second sample, the resolution is about 0.20% of one CPU, so zero is not an exact zero-cost claim.

| Case | RSS start/end (KiB) | CPU result | Address-space limit |
|---|---:|---|---:|
| Unconstrained | 18,396 / 18,396 | 0 ticks in 5 s | none |
| Constrained | 18,532 / 18,532 | 0 ticks in 5 s | 256 MiB |
| Constrained | 18,412 / 18,412 | 0 ticks in 5 s | 128 MiB |

### Chunk I/O harness

Each case wrote 64 MiB as sixteen 4 MiB chunks, called `fsync`, read it back, and verified SHA-256. All three cases passed reconstruction and byte-count checks. These are single-run, page-cache-affected measurements, not a physical-disk benchmark.

| Case | Max RSS (KiB) | Write throughput (MiB/s) | Read + hash (MiB/s) | `fsync` (ms) |
|---|---:|---:|---:|---:|
| Unconstrained | 69,828 | 138.7 | 24.8 | 0.320 |
| 256 MiB address-space limit | 69,828 | 319.1 | 26.0 | 0.355 |
| 128 MiB address-space limit | 69,828 | 283.9 | 26.2 | 0.425 |

`RLIMIT_AS` limits address space, not cgroup RSS or device memory. The zero physical-read byte counter and nonzero write counter show why these numbers cannot be interpreted as target-disk performance. Raw values are in [results/idle.csv](results/idle.csv), [results/io.csv](results/io.csv), and [results/summary.json](results/summary.json).

## Validation and limitations

All six rows in [results/validation.csv](results/validation.csv) passed. The harness checks idle sampling, file size, byte counts, and SHA-256 reconstruction.

This is not an agent measurement:

- No representative home-node agent implementation exists yet in the docs-first repository.
- The idle process and I/O workload are only harness baselines.
- No Docker, QEMU, ARM, Freebox, or Raspberry Pi test was performed.
- The sandbox filesystem and page cache can make I/O substantially faster than target hardware.
- Single-run timings are not stability or thermal measurements.

## Target test matrix and next steps

See [test_matrix.csv](test_matrix.csv). Freebox Delta/Pop/Ultra and Raspberry Pi ARM64 rows are explicitly **not run**.

Next steps:

1. Agree on idle RSS, peak RSS, CPU, startup, and disk-I/O budgets for box-class hardware.
2. Measure a representative headless-agent prototype using the same Docker image and Linux package intended for distribution.
3. Run the target matrix on at least one real Freebox and one ARM Linux device, recording raw metrics and stability under the selected memory limit.
4. Update ADR-0005 and docs/02 only after those measurements support a hardware floor.

## Reproduce

Run `python analysis.py` on a Linux system with Python and pandas. The script writes environment, idle, I/O, validation, and summary outputs under `results/`. It uses `/proc` and `RLIMIT_AS`; it does not require Docker or target hardware.

# Spike S6: home-node footprint

Status: in progress. Local throwaway harness and lifecycle prototype baselines were completed on 2026-12-20 and 2026-12-21. The representative product agent and target hardware have not been validated. ADR-0005 remains unchanged; ADR-0020 sets the planning minimum.

## Question

Can the headless home-node agent run comfortably inside Freebox VM/Docker constraints and on Raspberry Pi class hardware? Measure idle RAM, CPU, and disk I/O, then validate the ADR-0020 hardware floor and agent resource envelope.

ADR-0005 requires one portable Docker image and Linux package/binary, ARM-friendly operation, and testing on at least one real Freebox before beta.

## Minimum requirements

ADR-0020 sets the minimum reference at Raspberry Pi 3 Model B class: 1 GB RAM, a quad-core 1.2 GHz 64-bit CPU, microSD or USB storage sized for the required complete copy, and 100 Base Ethernet or an equivalent LAN. The software baseline is 64-bit ARMv8/AArch64 Linux with a native package/binary. The provisional S6 planning budget is 512 MiB of RAM for the agent and runtime within the device's 1 GB total, with no swap-dependent correctness. These are planning requirements, not measured support claims. See [ADR-0020](../../adr/0020-raspberry-pi-3-minimum-home-node.md).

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
| Unconstrained | 18,472 / 18,472 | 0 ticks in 5 s | none |
| Constrained | 18,664 / 18,664 | 0 ticks in 5 s | 256 MiB |
| Constrained | 18,552 / 18,552 | 0 ticks in 5 s | 128 MiB |

### Chunk I/O harness

Each case wrote 64 MiB as sixteen 4 MiB chunks, called `fsync`, read it back, and verified SHA-256. All three cases passed reconstruction and byte-count checks. These are single-run, page-cache-affected measurements, not a physical-disk benchmark.

| Case | Max RSS (KiB) | Write throughput (MiB/s) | Read + hash (MiB/s) | `fsync` (ms) |
|---|---:|---:|---:|---:|
| Unconstrained | 70,140 | 146.7 | 23.6 | 0.255 |
| 256 MiB address-space limit | 70,140 | 312.3 | 23.9 | 0.292 |
| 128 MiB address-space limit | 70,140 | 162.0 | 21.1 | 6.255 |

`RLIMIT_AS` limits address space, not cgroup RSS or device memory. The zero physical-read byte counter and nonzero write counter show why these numbers cannot be interpreted as target-disk performance. Raw values are in [results/idle.csv](results/idle.csv), [results/io.csv](results/io.csv), and [results/summary.json](results/summary.json).

### Lifecycle prototype harness

`prototype.py` runs a Python child through startup, a 5-second idle sample, and the same 64 MiB chunk I/O workload. It keeps a 4 MiB chunk buffer alive and applies an address-space limit before startup. These are harness measurements, not product-agent measurements.

| Case | Startup (s) | Ready RSS (KiB) | Idle RSS (KiB) | Max RSS (KiB) | Write (MiB/s) | Read + hash (MiB/s) |
|---|---:|---:|---:|---:|---:|---:|
| 512 MiB address-space limit | 0.0016 | 22,076 | 22,080 | 69,576 | 228.0 | 20.3 |
| 256 MiB address-space limit | 0.0015 | 22,028 | 22,116 | 69,576 | 297.9 | 25.2 |
| 128 MiB address-space limit | 0.0016 | 22,176 | 22,212 | 69,576 | 336.8 | 25.6 |

Idle CPU showed zero scheduler ticks in all three cases; the sample resolution is about 0.20% of one CPU. All 12 prototype validation checks passed: startup within 30 seconds, idle sample completed, I/O reconstruction valid, and max RSS within the address-space budget. Raw values are in [results/prototype.csv](results/prototype.csv), [results/prototype_validation.csv](results/prototype_validation.csv), and [results/prototype_summary.json](results/prototype_summary.json).

## Validation and limitations

All six rows in [results/validation.csv](results/validation.csv) passed. The harness checks idle sampling, file size, byte counts, and SHA-256 reconstruction.

This is not an agent measurement:

- No representative home-node agent implementation exists yet in the docs-first repository.
- The idle process and I/O workload are only harness baselines.
- No Docker, QEMU, ARM, Freebox, or Raspberry Pi test was performed.
- The sandbox filesystem and page cache can make I/O substantially faster than target hardware.
- Single-run timings are not stability or thermal measurements.

## Provisional acceptance criteria

These are planning criteria for the representative product agent, not measured support claims:

- Memory: peak RSS of the agent and runtime stays at or below 512 MiB during startup, idle, and chunk I/O; correctness never depends on swap.
- Startup: the agent is ready within 30 seconds on target hardware.
- Idle CPU: average usage stays at or below 5% of one CPU over 60 seconds.
- Chunk I/O: each 4 MiB write, `fsync`, read, and hash cycle completes within 30 seconds.
- Stability: 60 seconds idle plus 16 chunk I/O cycles complete without errors or unbounded memory growth.

The 512 MiB budget remains provisional until the product agent and target hardware are measured.

## Target test matrix and next steps

See [test_matrix.csv](test_matrix.csv). Freebox Delta/Pop/Ultra and Raspberry Pi 3 Model B/B+ rows are explicitly **not run**.

Next steps:

1. Confirm the provisional acceptance criteria and ADR-0020 512 MiB budget with the representative product agent.
2. Measure a representative headless-agent prototype using the same Docker image and Linux package intended for distribution.
3. Run the target matrix on at least one real Freebox and Raspberry Pi 3 Model B/B+, recording raw metrics and stability under the selected memory limit.
4. If measurements require a different floor or envelope, supersede ADR-0020 with a new ADR and keep docs/02 aligned; do not rewrite accepted ADR text.

## Reproduce

Run `python analysis.py` and `python prototype.py` on a Linux system with Python and pandas. The scripts write baseline and lifecycle outputs under `results/`. They use `/proc` and `RLIMIT_AS`; they do not require Docker or target hardware.

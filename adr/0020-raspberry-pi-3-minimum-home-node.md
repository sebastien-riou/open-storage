# ADR-0020: Raspberry Pi 3 Model B class is the minimum home-node hardware reference

Status: accepted (planning minimum; S6 target-device validation pending)

## Context

ADR-0005 makes the home node a first-class MVP device class but leaves its minimum hardware floor open. Spike S6 has only an x86_64 harness baseline so far; it cannot validate ARM, Docker, Freebox, storage, or network behavior.

The official [Raspberry Pi 3 Model B specifications](https://www.raspberrypi.com/products/raspberry-pi-3-model-b/) list a quad-core 1.2 GHz 64-bit BCM2837 CPU, 1 GB RAM, microSD storage, and 100 Base Ethernet. The [Raspberry Pi 3 Model B+ specifications](https://www.raspberrypi.com/products/raspberry-pi-3-model-b-plus/) list a faster 1.4 GHz ARMv8 CPU, the same 1 GB RAM class, and faster networking. The Model B is therefore the conservative common reference for the Raspberry Pi 3 range.

## Decision

1. **Minimum hardware reference.** The minimum supported home-node reference is a Raspberry Pi 3 Model B class device: 1 GB RAM, a quad-core 1.2 GHz 64-bit CPU, microSD or USB storage, and 100 Base Ethernet or an equivalent LAN. Model B+ devices belong to the same reference class but do not raise or lower the minimum.
2. **Software baseline.** Use 64-bit ARMv8/AArch64 Linux. A native Linux package or binary is the minimum installation path. The Docker image remains a distribution artifact, but Docker support on the Pi 3 must be validated separately and is not assumed.
3. **Provisional resource envelope.** For S6 planning, target 512 MiB of RAM for the agent and its runtime within the device's 1 GB total, leaving room for the operating system. Correctness must not depend on swap. This is a design budget, not a measured agent result.
4. **Storage and network.** Usable storage capacity must be sized for the complete copy required by ADR-0012; microSD capacity and disk throughput are not fixed guarantees of this ADR. The reference network is 100 Base Ethernet or an equivalent LAN, with no throughput guarantee until S6 measures it.
5. **Validation.** S6 must measure a representative agent on the Pi 3 Model B and Model B+, including idle and peak memory, CPU, startup, storage I/O, and stability under the selected memory limit. If the measurements require a different floor or envelope, a new ADR must supersede this decision; accepted ADR text must not be rewritten silently.

## Consequences

- Raspberry Pi 3 Model B is the lowest common denominator; Model B+ is a faster member of the same target class, not a separate minimum.
- Devices with less than 1 GB RAM, 32-bit-only ARMv7 userlands, and Docker-only deployment are not claimed as minimum supported configurations.
- The 512 MiB budget is provisional until S6 measures the actual agent and runtime. Failure to meet it requires design work or a new ADR, not an unsupported support claim.
- Freebox requirements remain separate and still require the real-device test required by ADR-0005.

# Home-node agent

## Status

Skeleton for the headless home-node agent. ADR-0025 selects Rust, and ADR-0020 defines the Raspberry Pi 3 Model B class planning minimum.

## Deployment

- Native Linux package or binary
- Docker image
- systemd service for Linux deployment

## Sections to complete

- Installation and configuration
- Storage layout
- Resource limits and no-swap correctness
- Logging and health checks
- Upgrade and recovery
- Target hardware measurements

## Target validation

The [Raspberry Pi 3 S6 guide](https://github.com/sebastien-riou/open-storage/blob/main/spikes/S6/raspberry-pi-3-guide.md) defines the initial target procedure.

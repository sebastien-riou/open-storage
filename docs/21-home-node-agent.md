# Home-node agent

## Status

Skeleton for the headless home-node agent. ADR-0025 selects Rust, and ADR-0020 defines the Raspberry Pi 3 Model B class planning minimum. ADR-0030 defines its provider-operated subscription service role.

## Deployment

- Native Linux package or binary
- Docker image
- systemd service for Linux deployment

## Provider-operated subscription service

Under ADR-0030, a provider can operate this same agent as the single supported remote storage subscription service type. The service uses a scoped storage-peer identity separate from vault keys, participates directly in barter, and transfers bulk encrypted data directly with other storage peers without phone relay. Provider onboarding remains later-phase.

## Sections to complete

- Installation and configuration
- Storage layout
- Resource limits and no-swap correctness
- Logging and health checks
- Upgrade and recovery
- Target hardware measurements

## Target validation

The [Raspberry Pi 3 S6 guide](https://github.com/sebastien-riou/open-storage/blob/main/spikes/S6/raspberry-pi-3-guide.md) defines the initial target procedure.

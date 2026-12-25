# 00 - Vision

Status: draft

## One-liner

Encrypted, distributed storage that ordinary people can set up in minutes: their devices stay in sync, their data never leaves their control unencrypted, and they can optionally trade spare storage space with other users.

## Goals

1. **Easy**: setup in minutes on mainstream devices (iPhone, Android, Linux, Windows, macOS). No CLI, no config files for the basic path.
2. **Private by construction**: data is encrypted on-device before it is transmitted or stored anywhere else. Peers holding data cannot read it.
3. **Reliable**: a user's data survives the loss or replacement of any single device, with repair happening automatically.
4. **No central project dependency**: works peer-to-peer between user devices; the project does not host data or keys. Phone-only setups use independent providers and barter peers under ADR-0029 and ADR-0030.
5. **Fair sharing**: users can contribute storage in exchange for storage through barter, without money or cryptocurrency for the exchange itself. Phone-only users must participate and use a remote storage provider under ADR-0029 and ADR-0030.

## Audience

Non-technical users first, technical users second. The design must assume no user expertise in cryptography, networking, or storage.

## Success criteria (initial sketch)

- A non-technical user can install the app on a phone and a computer and have a folder syncing within 10 minutes, without reading documentation.
- Losing any one device never loses data that was synced before the loss.
- A storage-sharing participant's data meets its durability target even if 30% of peer capacity churns monthly (target to be validated).
- An audit of the sharing protocol shows no unencrypted content ever leaves a device.

## Open questions

- Product name, brand, and platform-native feel per OS.
- Free vs paid tiers if any infrastructure (relays, push) is needed.

# ADR-0027: Phone-only setup is valid and the home node is optional

Status: superseded by ADR-0029

## Context

The architecture diagram and ADR-0005 made the home node look mandatory. Many users may have only a smartphone. The home node should remain supported as an optional always-on device class, not as a requirement for setup, sync, or confidentiality.

ADR-0005 assumed that every user needed a mostly-online device and that the home node was the preferred durability anchor. That assumption does not match phone-only users.

## Decision

1. A phone alone is a valid minimal setup. Desktop and home node are optional additional devices.
2. The home node remains supported in the MVP as an optional headless Linux agent for users with suitable always-on hardware. It can provide LAN sync and durability benefits but is not required.
3. ADR-0005 is superseded. Its portable packaging and peer model remain useful background, but its mostly-online-device assumption and preferred durability-anchor role are withdrawn.
4. Phone-only durability and recovery expectations must be defined separately. This ADR does not claim that losing the only phone is harmless.

## Consequences

* Setup and sync must work without a desktop or home node.
* The complete-copy invariant still requires at least one complete copy in the user's own storage. For a phone-only setup, that copy is on the phone.
* Home node testing remains part of the MVP definition of done because support is still delivered, but it is not a user prerequisite.
* Documentation and diagrams must mark optional devices explicitly.

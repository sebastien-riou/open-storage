# ADR-0028: Phone-only setups use remote storage subscription instead of home node

Status: superseded by ADR-0029

## Context

ADR-0027 made phone-only setup valid and the home node optional, but left phone-only durability open. Many users have only a smartphone and no suitable always-on hardware. ADR-0011 already allows independent service providers to operate managed storage on behalf of subscribers.

## Decision

1. A phone alone is a valid minimal setup for sync. Desktop and home node are optional additional devices.
2. For phone-only durability, the preferred alternative to a home node is a remote storage subscription. The subscription provides an always-on independent replica and can replace the home node's durability-anchor role.
3. The phone still holds the user's complete copy when it is the only user-owned device. A remote subscription is never the sole copy and never receives plaintext or keys.
4. The home node remains an optional self-hosted alternative when suitable hardware is available.
5. Provider onboarding remains a later-phase capability under ADR-0011. This ADR does not make remote subscription an MVP requirement.

## Consequences

* A phone-only setup with a subscription consists of the phone complete copy plus a remote independent replica.
* Placement still includes the user's own devices plus at least one independent source, so a single provider outage or bankruptcy degrades rather than destroys the vault.
* Documentation and diagrams must show remote storage subscription as the phone-only alternative to a home node.
* Phone-only recovery and durability runbooks still need to be written.

# 10 - Service providers (managed storage on behalf of subscribers)

Status: draft. Depends on ADR-0011, ADR-0013, ADR-0022, and ADR-0029.

## Motivation

Some users want the benefits of decentralized storage without operating hardware themselves. Service providers (ISPs, hosters, storage companies) can operate storage capacity on behalf of their subscribers, while subscribers keep using the official app.

## Integration models

| Model | What the provider runs | App experience |
|---|---|---|
| A. Peer fleet (recommended) | Standard home-node software at scale | App connects as to any peer; same protocol, same challenges |
| B. Provider API | Storage endpoints behind a provider API speaking the peer protocol | App provisions scoped identity, configures endpoints |
| C. Discovery/relay only | Directory or relay, no storage | App uses provider for finding peers; storage still peer-to-peer |

Model A is preferred: maximum interoperability, minimal custom protocol surface, and the provider's software is auditable like any other peer.

## Enrollment flow (official app)

1. User picks a provider from a list inside the official app and links their provider account (existing ISP/hoster login or a provider-issued code).
2. The app generates a **scoped storage identity** on the device (hybrid keypairs, ADR-0008). The private keys never leave the device.
3. The provider whitelists the identity's public key for capacity. From then on, the app stores/retrieves ciphertext through that identity exactly like any peer.
4. No provider-specific app, SDK, or agent is required from the subscriber.

## What the provider can and cannot do

| Capability | Provider has it? |
|---|---|
| Read subscriber data or keys | No (zero-knowledge, encrypted client-side) |
| Refuse/delete capacity, go offline | Yes (churn event; repair loop handles it) |
| Observe volume, timing, and subscriber connection graph | Yes (metadata, docs/01) |
| Fake capacity / fail integrity challenges | Detectable (docs/06), reputation and eviction apply |
| Lock subscribers in | No (client-side placement, portability, ADR-0011) |
| Operate a discovery directory | Yes, if listed under ADR-0013; discovery-only, signed records, metadata caveats apply |

## Placement and durability policy

- A vault's placement always includes at least one independent source and, when available, the user's own devices. Phone-only setups must use a provider subscription and barter participation under ADR-0029. A single provider never becomes the sole copy of anything. Provider diversity alone does not guarantee failure-domain independence.
- Multi-provider support: a user may enroll several providers; placement spreads across them. Switching providers is a placement change with re-replication, not a provider-performed migration.
- Failure-domain isolation: placement requests default to distinct failure domains for all replicas, including all user-owned replicas (ADR-0022, ADR-0029). Providers advertise signed failure-domain metadata; strict external placement requires independent attestation (ADR-0023). Unknown or conflicting domains do not count toward strict placement, and repair re-places collisions.
- Provider SLAs (uptime, support) are a commercial layer above the protocol; the protocol-level guarantees remain challenges, scoring, eviction, and repair (docs/06).

## Metadata note (accepted trade-off)

The provider's infrastructure sees which subscriber stores what volume and when, and which other subscribers fetch those shards. A provider-operated directory additionally sees discovery queries and potentially sharing relationships. This is inherent to outsourcing infrastructure. Mitigations for later phases: padding/cover traffic, grouping shares to reduce graph leakage, relayed or anonymous directory access. Recorded in docs/01.

## Relationship to the barter network (docs/05)

- Providers contribute professional, always-on capacity; barter users contribute personal capacity. Both are peers with the same protocol guarantees.
- Phone-only users must participate in the barter exchange under ADR-0029; provider capacity alone does not satisfy this requirement.
- Barter accounting remains per-pair and optional; providers may alternatively charge subscribers directly (out of protocol scope, ADR-0011).
- A provider's high uptime makes it the highest-quality capacity source; reputation and challenge scoring treat it accordingly.

## Phasing

- Not in MVP. The peer/placement interfaces built for MVP must simply not assume "peer = personal device".
- Later phase: provider onboarding UI in the official app, provider and identity directory listing (discovery metadata caveats apply, ADR-0013), provider interoperability test suite, and phone-only barter participation required by ADR-0029.

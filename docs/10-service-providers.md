# 10 - Service providers (managed storage on behalf of subscribers)

Status: draft. Depends on ADR-0011, ADR-0013, ADR-0022, ADR-0029, and ADR-0030.

## Motivation

Some users want the benefits of decentralized storage without operating hardware themselves, and phone-only users should not need a complete copy on the phone. Service providers can operate storage capacity on behalf of their subscribers while subscribers keep using the official app.

## Supported subscription service

For now, the only supported remote storage subscription service type is a provider-operated open-storage peer agent (the headless home-node software). It implements the standard peer protocol and participates directly in the barter exchange.

| Aspect | Supported model |
|---|---|
| Software | The provider runs the open-storage peer agent. No provider-branded subscriber app or proprietary storage API is required. |
| Barter | The service peer offers and consumes capacity directly with other storage peers and maintains scoped barter accounting. |
| Bulk data | Encrypted chunks, replication, repair, and barter transfers go directly between storage peers. The phone is not a bulk-data relay. |
| Control | The official app remains responsible for enrollment, manifests, keys, recovery, and placement policy. |
| Zero knowledge | The service sees encrypted chunks and metadata only. It never receives plaintext, vault keys, or recovery material. |

Provider-specific API, discovery/relay-only, and phone-proxied models are not supported subscription types at this stage. Adding another model requires a future ADR.

## Enrollment flow (official app)

1. User picks a provider from a list inside the official app and links their provider account.
2. The service generates a **scoped storage-peer identity** keypair and proves control of its public key. The official app enrolls that public key and authorizes scoped capacity and placement. The service holds its peer private key; this key is separate from vault keys and cannot decrypt vault data.
3. The provider whitelists the identity's public key for capacity and direct barter participation.
4. The service can exchange encrypted bulk data and participate in barter directly with other storage peers. The phone is not a bulk-data relay; it remains the control plane and can fetch on-demand content for local use.
5. No provider-specific subscriber app or SDK is required. The provider operates the open-storage peer agent.

## What the provider can and cannot do

| Capability | Provider has it? |
|---|---|
| Read subscriber data, vault keys, or recovery material | No (zero-knowledge, encrypted client-side) |
| Hold its own scoped storage-peer identity private key | Yes, only for peer authentication and barter accounting; it cannot decrypt vault data |
| Refuse/delete capacity, go offline | Yes (churn event; repair loop handles it) |
| Observe volume, timing, and subscriber connection graph | Yes (metadata, docs/01) |
| Fake capacity / fail integrity challenges | Detectable (docs/06), reputation and eviction apply |
| Lock subscribers in | No (client-side placement, portability, ADR-0011) |
| Operate a discovery directory | A separate ADR-0013 role, discovery-only; not a supported subscription model by itself |

## Placement and durability policy

- A vault's placement always includes at least one independent source and, when available, the user's own devices. Phone-only setups must use the supported provider subscription and barter participation under ADR-0029 and ADR-0030. A single provider never becomes the sole copy of anything. Provider diversity alone does not guarantee failure-domain independence.
- Multi-provider support: a user may enroll several providers of the supported type; placement spreads across them. Switching providers is a placement change with re-replication, not a provider-performed migration.
- Failure-domain isolation: placement requests default to distinct failure domains for all replicas, including all user-owned replicas (ADR-0022, ADR-0029). Providers advertise signed failure-domain metadata; strict external placement requires independent attestation (ADR-0023). Unknown or conflicting domains do not count toward strict placement, and repair re-places collisions.
- Approved replication and repair transfers between storage peers can happen directly without phone relay under ADR-0030. The phone remains the control point for placement policy and recovery. Autonomous repair while the phone is offline remains later-phase design.
- Provider SLAs (uptime, support) are a commercial layer above the protocol; the protocol-level guarantees remain challenges, scoring, eviction, and repair (docs/06).

## Metadata note (accepted trade-off)

The provider's infrastructure sees which subscriber stores what volume and when, and which other subscribers fetch those shards. A provider-operated directory additionally sees discovery queries and potentially sharing relationships. This is inherent to outsourcing infrastructure. Mitigations for later phases: padding/cover traffic, grouping shares to reduce graph leakage, relayed or anonymous directory access. Recorded in docs/01.

## Relationship to the barter network (docs/05)

- Providers and personal barter peers use the same open-storage peer protocol and direct bulk data path.
- Phone-only users must enroll a supported provider and participate in barter under ADR-0029 and ADR-0030. The enrolled service peer can perform direct barter exchanges under scoped authorization; provider capacity alone does not replace independent placement or recoverability requirements.
- Barter accounting is per-pair. The service peer uses its scoped identity to account directly without phone relay. Provider billing is a separate commercial layer and does not remove the phone-only barter requirement.
- A provider's high uptime makes it a high-quality capacity source; reputation and challenge scoring treat it accordingly.

## Phasing

- Not in MVP. The peer and placement interfaces built for MVP must not assume "peer = personal device".
- Later phase: provider onboarding UI in the official app, scoped service identity enrollment and revocation, provider interoperability test suite, direct barter peer onboarding, and phone-only durability and recovery runbooks.
- Provider and identity directory listing remains a separate ADR-0013 concern. Other subscription integration models require a future ADR.

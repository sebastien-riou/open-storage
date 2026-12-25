# ADR-0011: Service providers may operate storage on behalf of subscribers; the official app remains the client

Status: accepted; phone-only requirement in ADR-0029; direct peer subscription model amended by ADR-0030

## Context

Some users are attracted by the decentralized nature of the project but deterred by having to install and maintain hardware (home node) themselves. We want service providers (ISPs, hosters, storage companies) to offer managed storage services on behalf of their subscribers, while subscribers keep using the official app with no provider-specific software.

## Decision

1. **The official app remains the only client.** No provider-branded app, no separate enrollment product. A provider integration is a configuration step inside the official app.
2. **A provider is a peer class, not a new trust root.** The provider operates standard peers (home-node software at scale, or an equivalent API speaking the same protocol). Subscribers' apps connect to them exactly as to any other peer: same chunk protocol, same integrity challenges, same encrypted manifests.
3. **Zero-knowledge to the provider is preserved.** The app generates and holds all keys on the subscriber's device. A scoped storage identity may be provisioned in-app at enrollment, but no private key is ever handed to the provider, who therefore cannot read data or derive any key.
4. **Metadata exposure is acknowledged and documented** (docs/01, docs/10): the provider's infrastructure can observe which subscriber stores what volume and when, and the connection graph between subscribers. This is the price of outsourcing infrastructure and is a conscious product trade-off, not a hidden one.
5. **Portability is mandatory**: placement lives client-side; switching providers is a placement change with re-replication, never a data migration performed by a provider. No lock-in.
6. **Provider billing/monetization is out of protocol scope.** Providers handle their own business model; the barter network (docs/05) remains available alongside as an alternative capacity source.
7. **Durability is never delegated blindly**: placement policy must spread a vault across the user's own devices plus at least one independent source, so a single provider outage, bankruptcy, or compromise degrades rather than destroys the vault (repair loop, docs/06).

## Consequences

- No crypto or format changes: providers reuse the home node software stack (ADR-0005) or an equivalent implementation of the peer protocol.
- The official app gains a future provider-onboarding UI (later phase, not MVP): provider list, account linking, scoped identity provisioning.
- Provider-side software must pass the same interoperability and security review as any peer; challenges (docs/06) are the enforcement mechanism for claimed capacity.
- The project itself still never hosts user data or keys (docs/08): providers are independent third parties, not the project.

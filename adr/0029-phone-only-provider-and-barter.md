# ADR-0029: Phone-only setups require provider storage and barter participation

Status: accepted; direct peer subscription model amended by ADR-0030

Supersedes: ADR-0028
Amends: ADR-0003, ADR-0004, ADR-0011, ADR-0012, ADR-0018, ADR-0022, ADR-0023

## Context

ADR-0028 required the phone to hold the complete copy for a phone-only setup. This does not match users who want storage precisely because their phone cannot hold their whole vault. A phone-only user still needs always-on remote capacity and reciprocal participation in storage sharing.

## Decision

1. **No phone complete-copy requirement.** A phone is a sync client and optional pinned cache. It does not have to store the complete vault, and a phone-only setup defaults existing content to online-only placeholders.
2. **Provider and barter are mandatory for phone-only setups.** A setup with only a phone must enroll a remote storage provider and participate in the barter exchange. It is not a complete or durable setup without both. A remote subscription provides always-on encrypted capacity; barter peers provide reciprocal capacity and additional placement. A desktop or home node can be added as an optional self-hosted alternative.
3. **Recoverability replaces the local complete-copy invariant.** The vault must remain recoverable from its placement across provider and barter peers. No single provider may be the sole copy, and placement must preserve the required failure-domain independence and repair policy.
4. **Zero knowledge is unchanged.** Provider and barter peers receive only encrypted chunks and metadata, never plaintext or private keys. The phone retains the user's recovery material and keys.
5. **Selective sync remains.** Users can pin content available offline on any device, but pinning is optional and must not be required to make a phone-only vault recoverable.
6. **Replication review required.** ADR-0018's "plus the user's complete copy" clause does not apply to phone-only setups. The previous total-replica planning result cannot be carried over without a local complete copy; phone-only replication and durability must be recalculated before a numerical claim is made.
7. **Phasing.** Provider onboarding and external barter remain later-phase capabilities under ADR-0003 and ADR-0011. Phone-only durable setup is therefore a later-phase requirement, not an MVP promise.

## Consequences

- Phone-only users need a provider subscription and must contribute to barter exchange.
- Phone storage can remain selective, with online-only files downloaded on demand.
- Recovery depends on provider and barter availability as well as the recovery phrase.
- ADR-0012's local complete-copy safeguard is replaced by a recoverability safeguard. ADR-0018, ADR-0022, and ADR-0023 references to a user-owned complete copy are interpreted as any user-owned replica where applicable.
- Documentation, durability spikes, and recovery runbooks must cover provider outage, bankruptcy, barter churn, and phone loss.

# ADR-0030: Subscription services are direct open-storage barter peers

Status: accepted

Amends: ADR-0011, ADR-0029

## Context

ADR-0029 requires phone-only setups to use remote storage and barter without requiring a complete copy on the phone. It does not restrict the subscription integration model or define the bulk data path.

For now, the supported remote storage subscription service is a provider-operated instance of the open-storage peer agent (the headless home-node software). The service must be able to participate directly in the barter exchange and transfer bulk encrypted data directly with other storage peers, without the phone relaying those transfers.

## Decision

1. **Single supported subscription service type.** A remote storage subscription service runs the open-storage peer agent and implements the standard peer protocol. Provider-specific APIs, discovery/relay-only services, and phone-proxied storage are not supported subscription types at this stage. A future ADR is required to add another model.
2. **Direct barter participation.** The service peer offers and consumes capacity directly with other storage peers. It uses its scoped storage-peer identity for authenticated storage operations, integrity checks, and barter accounting. Bulk encrypted chunks, replication, repair, and barter transfers between storage peers do not require the phone to relay them.
3. **Phone remains the control plane.** The official app remains responsible for enrollment, vault manifests, keys, recovery, placement policy, and user-initiated on-demand downloads. The phone is not a bulk-data proxy for storage-peer transfers. On-demand downloads for local use remain possible and are distinct from peer-to-peer bulk transfer.
4. **Scoped service identity, not vault keys.** The service has a scoped storage-peer identity established at enrollment. The service holds the corresponding private key for peer authentication and barter accounting only. This identity is separate from vault keys and cannot decrypt vault data. The official app enrolls the service public key and authorizes scoped capacity and placement. The service never receives the recovery phrase, raw root key, vault private keys, container keys, or content keys.
5. **Zero knowledge and portability are unchanged.** The provider sees only encrypted chunks and metadata, never plaintext or vault keys. Placement remains client-side; switching providers requires re-replication, not a provider-performed migration.
6. **Phone-only requirements remain.** A phone-only setup must use the supported remote storage subscription and participate in barter under ADR-0029. No single provider may be the sole copy, and the phone does not need to hold a complete copy. Replication and durability still require review under ADR-0029.
7. **Phasing.** This service type and direct barter participation remain later-phase capabilities under ADR-0003 and ADR-0011; they are not MVP promises.

## Consequences

- Provider onboarding and interoperability testing focus on the open-storage peer agent rather than provider-specific APIs.
- Bulk data transfer, replication, repair, and barter accounting can occur directly between storage peers without phone relay.
- Service peer identity enrollment, revocation, and delegation of autonomous repair or barter decisions require later-phase protocol specification.
- ADR-0011's equivalent-API and device-held scoped identity clauses are narrowed for subscription services; ADR-0029's no-private-keys wording is clarified to mean vault keys and recovery material, not the service's own scoped peer identity key.
- Other subscription integration models require a future ADR.
- Phone-only replication and durability review under ADR-0029 remains necessary.

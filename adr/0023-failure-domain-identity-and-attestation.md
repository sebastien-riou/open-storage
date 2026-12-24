# ADR-0023: Failure-domain IDs are registry-issued and strict external placement requires independent attestation

Status: accepted; complete-copy wording amended by ADR-0029

## Context

ADR-0022 requires distinct failure domains for strict placement, and docs/12 defines the logical metadata. A peer can sign arbitrary domain claims or choose domain IDs that simulate independence. Signatures alone do not prove infrastructure truth. Strict placement needs a trust model for domain identity without making directories hosts for data or keys and without requiring a project-run registry.

## Decision

1. **Registry-issued opaque domain IDs.** For strict external placement, domain IDs are issued by a failure-domain registry, not chosen by the storage peer. Schema version 1 uses 16-byte random domain IDs bound to a subject identity and domain kind. User-owned devices may generate local IDs for home/ISP classification.
2. **Signed domain attestations.** A registry publishes signed attestation records binding the subject public identity to domain IDs and kinds, with issued_at and expires_at. Clients verify the registry signature and the subject's advertisement signature. Advertisements reference attestations by SHA-256 ID.
3. **Strict external placement requires independent attestation.** Strict placement of external peers requires at least one attestation from an independent registry and no conflicting trusted assertion. Self-declared metadata alone is best-effort. The provisional default is one independent issuer; users can configure additional trust anchors.
4. **Registry independence.** A registry operated by the storage peer or its provider does not count as independent attestation for that peer. Infrastructure-provider records can be evidence for a registry, but are not independent attestation when the same provider operates the peer.
5. **User-owned copies.** The user's own devices may use local home/ISP classification for the complete copy and other user-owned replicas. Their domain sets are included in placement collision checks.
6. **Fail closed on unknown or conflict.** Missing, expired, revoked, or conflicting trusted assertions are unknown for strict placement. The app must warn and require explicit acceptance of best-effort placement or selection of another peer; it must not silently downgrade.
7. **Multiple registries and staleness.** Clients may query multiple registries. Conflicts between trusted registries fail closed for strict placement. Expiry and revocation notices limit staleness. Registries remain metadata-only and never hold chunks, private keys, or container keys.
8. **Residual risk.** Registry issuance and attestation reduce accidental collisions and peer-chosen Sybil IDs but do not eliminate registry or provider collusion. Durability claims must retain conservative correlation assumptions when attestation is absent or untrusted.

## Consequences

- Registries need domain assertion issuance, expiry, revocation, and client trust configuration.
- Strict external placement can reduce available capacity; the UI must show the effective policy and warnings.
- Canonical advertisement and attestation encodings are defined in docs/13.
- Directory metadata and privacy caveats from ADR-0013 apply to domain assertions.
- ADR-0022 and ADR-0018 remain unchanged; residual collusion risk belongs in the durability model (docs/11).

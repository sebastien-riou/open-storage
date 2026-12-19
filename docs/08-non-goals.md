# 08 - Non-goals

Status: draft. The cheapest form of scope control.

We are NOT building (in v1, and possibly ever):

1. **Payments, tokens, or cryptocurrency** for the storage exchange. Barter only.
2. **Cross-user deduplication**. It leaks information (convergent encryption attacks) and breaks the privacy promise.
3. **Public file sharing links** (deferred; revisit as a product decision, docs/09). Snapshot bundles and identity shares cover the need without unauthenticated public serving.
4. **Backup of application data / system images**. Documents and media folders, not OS state.
5. **Real-time collaborative editing**. Read-write shared folders are deferred (docs/09); last-writer-wins with history is the contract within a user's own devices.
6. **Anonymity against global adversaries**. We protect data confidentiality and reasonable metadata hygiene, not full traffic-analysis resistance.
7. **Enterprise features** (SSO, admin consoles, compliance) until the consumer core is solid.
8. **Server-hosted storage operated by the project itself**. We may run bootstrap relays/directories, but never hold user data or keys. Independent third-party service providers running storage for their own subscribers ARE explicitly allowed (ADR-0011, docs/10); that is their business, not ours.
9. **Proxy re-encryption**. Rejected permanently unless a concrete protocol requirement appears that key wrapping cannot satisfy (ADR-0006).
10. **Provider-branded or provider-specific client apps**. The official app is the only client, also for provider subscribers (ADR-0011).

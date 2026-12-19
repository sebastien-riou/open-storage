# 08 - Non-goals

Status: draft. The cheapest form of scope control.

We are NOT building (in v1, and possibly ever):

1. **Payments, tokens, or cryptocurrency** for the storage exchange. Barter only.
2. **Cross-user deduplication**. It leaks information (convergent encryption attacks) and breaks the privacy promise.
3. **Public file sharing links** (v1). Focus on private sync first.
4. **Backup of application data / system images**. Documents and media folders, not OS state.
5. **Real-time collaborative editing**. CRDT-based co-editing of documents is out of scope; last-writer-wins with history is the contract.
6. **Anonymity against global adversaries**. We protect data confidentiality and reasonable metadata hygiene, not full traffic-analysis resistance.
7. **Enterprise features** (SSO, admin consoles, compliance) until the consumer core is solid.
8. **Server-hosted storage by the project itself**. We may run bootstrap relays/directories, but never hold user data or keys.

# ADR-0015: Fixed-size chunks and versioned chunk store format

Status: accepted; symmetric-suite clause amended by ADR-0016

## Context

The store format must support incremental sync, selective sync, envelope encryption, metadata-only key rotation, integrity challenges, and crypto-agility. Content-defined chunking reduces shift and deduplication benefits, but random per-chunk encryption already prevents cross-chunk deduplication. Fixed-size chunks are simpler for placement, repair, challenges, and manifest generation.

## Decision

1. **Fixed-size chunking.** Plaintext is split into 4 MiB chunks; the last chunk may be short. No padding. The 4 MiB value is provisional pending spike S3.
2. **Chunk blob.** Each chunk blob contains a format version, encryption suite identifier, length-prefixed nonce, ciphertext, and AEAD tag. All variable-length fields are length-prefixed and size-agnostic.
3. **Chunk identifier.** The chunk ID is SHA-256 of the ciphertext. The hash suite identifier is recorded in the manifest entry. Container key rotation does not change chunk IDs.
4. **Chunk encryption and keys.** Each chunk uses a random 256-bit content key. The symmetric suite is AES-256-GCM as directed by ADR-0016; XChaCha20-Poly1305 is not included in store format version 1. The content key is wrapped under the container key using a separate wrap key derived with HKDF and a fixed context. The wrapped content key is stored in the manifest entry. Chunk keys are not derived directly from the container key, because container rotation must remain a metadata operation.
5. **Manifest entry.** Each entry contains the chunk ID, plaintext size, ciphertext size, wrapped content key, wrapping suite identifier, and other required algorithm identifiers. Manifests are encrypted as chunks and signed with the hybrid signatures from ADR-0008.
6. **Integrity.** The AEAD tag verifies chunk ciphertext. Merkle proofs over chunk IDs support shard challenges. Per-chunk PQC signatures are not used.
7. **Selective sync presence.** Per-device presence is local cache metadata, not part of the signed vault manifest. An online-only placeholder references a manifest entry; on-demand download fetches the chunk blob by chunk ID.
8. **Format versioning.** Store format version 1 uses explicit algorithm identifiers and length-prefixed fields. Key-wrapping and signature suite rotation can be metadata-only. Changing the chunk encryption suite requires re-encryption and a new ADR.

## Consequences

- Fixed-size chunks simplify placement, repair, and challenges. Insertions into large files may require re-chunking subsequent chunks; content-defined chunking is deferred.
- The 4 MiB chunk size is provisional. Spike S3 measures throughput, manifest overhead, insertion behavior, and on-demand latency. A different size or content-defined chunking requires a new ADR.
- Manifest size grows with chunk count and must be monitored.
- Selective sync remains a local cache concern; vault-wide manifests do not expose other devices' presence.
- Key rotation and wrapped-key suite migration remain metadata operations; chunk ciphertext is never re-encrypted for key rotation.

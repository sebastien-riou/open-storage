# 13 - Failure-domain wire format

Status: draft. Canonical encoding for the docs/12 schema version 1 and ADR-0023 attestations.

## Encoding rules

- All integers are big-endian. `u8` is 1 byte, `u32` is 4 bytes, and `u64` is 8 bytes.
- Every variable-length field is a `u32` byte length followed by that many bytes. There is no padding, map ordering, or trailing data.
- Algorithm identifiers and human-readable details are UTF-8.
- A domain_id is exactly 16 raw bytes and an attestation_id is exactly 32 raw bytes, both without a length prefix. An attestation_id is the SHA-256 of the full canonical attestation record including its signature field.
- Optional fields use a `u8` presence flag: 0 means absent and 1 means present. A present optional field follows immediately.
- Timestamps are `u64` seconds since the Unix epoch in UTC.
- Fields appear in the listed order. Parsers reject non-canonical encodings and trailing bytes.
- A subject is encoded as algorithm_id (length-prefixed UTF-8) followed by public_key (length-prefixed bytes).
- A domain assertion is encoded as domain_kind (`u8`), domain_id (16 bytes), detail_present (`u8`), and, when present, detail (length-prefixed UTF-8).
- Domain kinds are 0=data_center, 1=availability_zone, 2=asn, 3=home_isp, 4=other. Placement policies are 0=best_effort, 1=strict.

## Signature input

For signed records, the record body contains all fields through signature_algorithm. The final field is signature, encoded as a length-prefixed byte string.

`signature_input = length_prefix(context) || context || record_body`

The context is also length-prefixed with `u32`. Context strings are:

- Advertisement: `open-storage/failure-domain-advertisement/v1`
- Attestation: `open-storage/failure-domain-attestation/v1`

signature_algorithm is length-prefixed UTF-8. Hybrid signature suite internals are defined by the ADR-0008 and ADR-0009 suite specifications; the signature field is opaque to this format.

## Advertisement record

Fields in order:

1. schema_version: `u8`, value 1
2. subject
3. domain_count: `u32`
4. domains: domain_count domain assertions
5. expires_at: `u64`
6. attestation_present: `u8`
7. attestation_id: 32 bytes, only when attestation_present is 1
8. signature_algorithm: length-prefixed UTF-8
9. signature: length-prefixed bytes

Strict external placement requires attestation_present=1 and a valid independent attestation under ADR-0023.

## Attestation record

Fields in order:

1. schema_version: `u8`, value 1
2. issuer_subject
3. subject
4. assertion_count: `u32`
5. assertions: assertion_count domain assertions
6. issued_at: `u64`
7. expires_at: `u64`
8. signature_algorithm: length-prefixed UTF-8
9. signature: length-prefixed bytes

The registry signature uses the attestation context. The subject signature in the advertisement binds the subject to the referenced attestation ID.

## Placement request record

Fields in order:

1. schema_version: `u8`, value 1
2. placement_unit: length-prefixed bytes
3. failure_domain_policy: `u8`
4. excluded_domain_count: `u32`
5. excluded_domain_ids: excluded_domain_count consecutive 16-byte domain IDs, without per-item length prefixes
6. replication_factor: `u32`
7. check_interval_seconds: `u32`

The request is carried inside the existing signed and encrypted protocol messages. This format adds no separate signature field.

## Placement record

Fields in order:

1. schema_version: `u8`, value 1
2. placement_unit: length-prefixed bytes
3. replica_id: length-prefixed bytes
4. subject
5. failure_domain_count: `u32`
6. failure_domain_ids: failure_domain_count consecutive 16-byte domain IDs, without per-item length prefixes
7. failure_domain_policy: `u8`
8. metadata_expires_at: `u64`
9. recorded_at: `u64`

This is an owner-side placement and repair record. If it is synchronized between the user's devices, it is encrypted and signed under the existing vault metadata rules.

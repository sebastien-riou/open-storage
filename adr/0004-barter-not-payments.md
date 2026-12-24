# ADR-0004: Storage sharing is barter-based, no payments

Status: accepted; phone-only exception in ADR-0029

## Context

Distributed storage networks typically incentivize providers with money or tokens (Storj, Sia, Filecoin). That adds payment rails, regulation, speculation, and abuse dynamics far outside our core competence, and it changes the product from "your storage" to "a marketplace".

## Decision

The sharing model is direct barter: I store your encrypted shards, you store mine. Reciprocity is tracked per pair of users; imbalance is resolved by throttling and eviction, not settlement.

## Consequences

- No payments infrastructure, no regulatory exposure, no token.
- Network bootstrapping is harder (no money to attract capacity); mitigated by the progressive unlock (docs/05) and by the fact that v1 works without sharing at all.
- A future paid tier (e.g. users buying capacity from the project for relays) would be a new ADR, kept out of the peer-to-peer protocol.

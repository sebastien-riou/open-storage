# ADR-0003: MVP is sync-only; storage sharing is v2

Status: accepted; phone-only durable setup deferred by ADR-0029

## Context

The full vision includes a barter-based storage sharing network. Building it in one step couples the hardest problems (durability against churn, reputation, integrity challenges) with the base product.

## Decision

v1 ships private multi-device sync only (docs/07-mvp-scope.md). The sharing layer (docs/05, docs/06) is designed in parallel but implemented as v2, behind interfaces stubbed with local-only implementations (the user's own devices act as the only peers).

## Consequences

- v1 is a complete, shippable product for early users.
- Interfaces for peers, placement, and challenge verification exist from the start so v2 does not require a rewrite.

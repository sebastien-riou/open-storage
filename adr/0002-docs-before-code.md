# ADR-0002: Write user documentation before real code

Status: accepted

## Context

The project's core risk is not implementation difficulty but design coherence: key management, mobile constraints, and the sharing economy interact. Code written before the design stabilizes tends to fossilize wrong decisions.

## Decision

All significant user-facing and architectural documentation (docs/) is written and iterated before production code. Feasibility studies and throwaway spikes (spikes/) are explicitly allowed and encouraged; spike code is never promoted to production.

## Consequences

- Slower apparent start, much lower risk of building the wrong thing.
- Spikes must be clearly labeled and disposable.

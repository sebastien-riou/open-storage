# ADR-0001: Record architecture decisions

Status: accepted

## Context

The project is design-led: user docs and decisions come before code. Decisions need to be revisitable without losing the reasoning.

## Decision

We use Architecture Decision Records as described by Michael Nygard. Each ADR is a short Markdown file in adr/, numbered sequentially, with: Status, Context, Decision, Consequences. ADRs are immutable once accepted; a revised decision gets a new ADR that supersedes the old one.

## Consequences

- Decisions are cheap to revisit: supersede, do not rewrite history.
- New contributors can reconstruct the "why" of the design from adr/ alone.

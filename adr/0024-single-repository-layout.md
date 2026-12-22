# ADR-0024: One repository is the provisional project layout

Status: accepted (provisional; revisit triggers are defined below)

## Context

The project currently has one private repository, a docs-first workflow, and multiple planned component classes: core protocol and storage code, a home-node agent, desktop clients, and mobile clients. These components share architecture decisions, protocol definitions, test evidence, and release concerns.

No production code base has been established yet. Public visibility, licensing, contributor access, and independent release requirements are not fixed. Creating several repositories by component now would add coordination and release overhead without a demonstrated isolation need.

## Decision

1. **Use one repository provisionally.** The repository sebastien-riou/open-storage remains the single project repository while the project is docs-first and private.
2. **Keep the current root structure.** Documentation remains in docs/, architecture decisions remain in adr/, and experiments and hardware measurements remain in spikes/.
3. **Add code by component when implementation starts.** Planned directories are core/ for protocol, cryptography, and storage code; agent/ for the home-node daemon and its packages; apps/ for desktop and mobile clients; and infra/ for CI, packaging, and release automation.
4. **Do not split by component count alone.** Desktop, mobile, agent, and core code may share one repository while they remain coupled through the same protocols and decisions.
5. **Revisit with a new ADR when a concrete boundary appears.** Triggers include a public/private visibility split, different contributor access requirements, independent release pipelines, or a demonstrated security or operational isolation need.
6. **Language and tool selection is separate.** This ADR does not choose implementation languages, frameworks, or build tools; those decisions require their own ADRs.

## Consequences

- Shared history, reviews, and architecture decisions remain simple while the project is small.
- The repository will need component-scoped CI and possibly CODEOWNERS as code grows.
- A later split is possible but requires migration and careful link and release planning.
- Accepted ADR text must not be rewritten silently; a superseding ADR is required to change this decision.

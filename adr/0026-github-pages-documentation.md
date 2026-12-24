# ADR-0026: GitHub Pages documentation deployment

Status: accepted

## Context

The documentation skeleton uses MkDocs with Material for MkDocs. The project needs a public documentation site while the GitHub repository remains private. GitHub Pages can be built from a private repository on eligible GitHub plans, but the published site is publicly accessible. A custom GitHub Actions workflow can build MkDocs and deploy the generated static site.

## Decision

1. Publish the documentation with GitHub Pages using a GitHub Actions workflow on pushes to `main` and manual workflow dispatches.
2. Build with Python 3.12 and `docs-requirements.txt`, then upload the generated `_site` directory as the Pages artifact.
3. Keep the repository private. Treat the generated documentation site as public and do not place sensitive material in `docs/`.
4. Retain `.readthedocs.yaml` as an alternative hosting configuration.
5. If Pages is not already enabled, complete the one-time repository settings step: Settings > Pages > Build and deployment > Source > GitHub Actions.

## Consequences

- Documentation changes on `main` deploy automatically after the workflow succeeds.
- The expected public site URL is `https://sebastien-riou.github.io/open-storage/`.
- Private-repository Actions usage may consume plan compute quota and incur charges after included usage.
- The workflow cannot enable Pages with the default `GITHUB_TOKEN`; the one-time settings step or an appropriately permissioned token is required.

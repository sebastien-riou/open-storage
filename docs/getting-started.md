# Documentation getting started

## Build locally

~~~bash
python -m venv .venv
. .venv/bin/activate
pip install -r docs-requirements.txt
mkdocs serve
~~~

The site is generated from docs/ using mkdocs.yml.

## Hosting

GitHub Pages is the selected public documentation host; see ADR-0026. The repository also includes .readthedocs.yaml for an alternative Read the Docs build using MkDocs.

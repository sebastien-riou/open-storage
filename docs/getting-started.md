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

The repository includes .readthedocs.yaml for a Read the Docs build using MkDocs. The documentation can also be hosted on GitHub Pages or another static host.

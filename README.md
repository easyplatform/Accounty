# Spark MCP Agent

This repository provides an HTTP MCP server for analysis workflows over use-case documents, dev definitions, and code.

## Start Here

- Setup and run instructions: [Usage.md](spec/Usage.md)
- Full functionality/specification: [Detailed_Spec.md](spec/Detailed_Spec.md)

## Main Entrypoint

- Server entrypoint: [main.py](main.py)

## Documentation

- MkDocs API reference source page: [reference.md](docs/api/reference.md)
- MkDocs spec pages:
  - [Usage.md (docs)](docs/spec/Usage.md)
  - [Detailed_Spec.md (docs)](docs/spec/Detailed_Spec.md)

## Build Docs

```bash
pip install -r requirements-docs.txt
mkdocs serve
```

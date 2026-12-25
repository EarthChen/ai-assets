---
name: python-development
description: "Use when writing or reviewing Python code (pytest, type hints, FastAPI, security, project structure), or setting up Python editor hooks."
---

# Python

Python conventions. Load only the reference matching the current task branch.

## Routing

| Task branch | Reference to read |
| --- | --- |
| Type hints, project layout, uv tooling commands, pyproject baseline | `references/patterns.md` |
| pytest: coverage, async tests, mocking, integration tests with real DB | `references/testing.md` |
| FastAPI services: app factory, async discipline, DI, schemas, security, testing | `references/fastapi.md` |
| Code-level security: secrets, SQL injection, deserialisation, auth, output rendering | `references/security.md` |
| PostToolUse hooks: format-on-edit, type-check-on-edit, print() detection | `references/hooks.md` |

## Project checks

Translate `uv run` examples to the project’s runner under the global tech-stack rule. Done when configured lint, type-check and test commands pass. Report measured coverage and any blocked checks.

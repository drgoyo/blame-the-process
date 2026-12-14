# Rule 00: Architecture, `uv` Runtime, and LibreChat Sandbox Boundaries

## 1. Strict `uv` Python Execution
- All local Python tooling, template generation, KB validation, bundling, and pytest runs MUST use project-local `uv run` or `.venv`.
- Global `pip install`, system-wide package mutations, or root/admin operations are strictly prohibited.

## 2. Clean-Room & 100% English Public Repository Rules
- All project documentation, system prompts, skills (`SKILL.md` + Python modules), Knowledge Base guides, Excel templates, tests, and presentation JSONs MUST be written exclusively in idiomatic Engineering English.
- Zero corporate identifiers, internal document codes, plant names, real customer claims, personal emails, or copyrighted verbatim standard PDF extracts may enter any tracked file or release archive.

## 3. LibreChat v0.8.8+ / v0.8.9+ Runtime Boundaries
- Code Interpreter skills execute inside a self-hosted, offline ClickHouse sandbox using Stateful Conversation Workspaces (`/mnt/data`).
- Skills MUST NOT invoke `pip install` at runtime, rely on external network calls, or perform fragile cross-skill Python module imports.
- All 10 skills couple loosely through `/mnt/data/case_kb_master.json` and `/mnt/data/case_briefing.md`.
- Every generated `.xlsx` export MUST enforce No-Same-Filename-Overwrite and pass standalone OOXML `verify_xlsx() == "PACKAGE_CHECK_PASSED"`.

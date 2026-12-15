# ChatGPT Plugin & Skills Bundle Notes (December 2026, v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`)
- **Import Targets:** ChatGPT `@plugin-creator` or Workspace/Enterprise Admin **`Upload plugin`**.

## Important December-2026 Execution Constraint & Recommended Routing
- **Standard Chat / Instant Script Constraint:** In ChatGPT (as of December 2026), **Standard Chat / Instant turns do not execute Python scripts bundled inside installed plugins**.
- **Interactive Coaching via Installed Plugin Skills:** Use these 11 `SKILL.md` skills in ChatGPT Plugins for structured Pre-8D triage, Two-Clocks SLA coaching, 3-Legged 5-Why reverse-logic moderation, CQI-18 Poka-Yoke selection, VDA 8D / VDA 6.3 checklists, and Partner-Not-Police Draft-First responses.
- **Full Deterministic Python & Excel Execution:** Whenever a case requires Zero-LLM-Math (`stats_8d.py`), 100% TOC/Numeric-Fidelity file parsing (`intake_toc_and_context.py`, `verify_fidelity.py`), 4-module Risk Assessment v3.1 (`run_risk_agent.py`), or 2-sheet VDA/AIAG `.xlsx` generation (`export_8d_suite.py`), use **`chatgpt_projects/` (ChatGPT Projects + Code Interpreter)** or **`codex_cli/` (OpenAI Codex CLI)**.

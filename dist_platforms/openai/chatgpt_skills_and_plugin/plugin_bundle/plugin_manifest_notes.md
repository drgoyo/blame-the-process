# ChatGPT Plugin & Skills Bundle Notes (December 2026, v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`)
- **Import Targets:** ChatGPT `@plugin-creator` or Workspace/Enterprise Admin **`Upload plugin`**.

## Important December-2026 Execution Constraint & Recommended Routing
- **Standard Chat / Instant Script Constraint:** In ChatGPT (as of December 2026), **Standard Chat / Instant turns do not execute Python scripts bundled inside installed plugins**.
- **Interactive Coaching via Installed Plugin Skills:** Use these 12 `SKILL.md` skills in ChatGPT Plugins for structured Pre-8D triage, 3-Step Context Understanding Gate, Two-Clocks SLA coaching, 3-Legged 5-Why moderation, Customer SQE wording protection, and Partner-Not-Police Draft-First responses.
- **Full Deterministic Python & Excel Execution:** Whenever a case requires Zero-LLM-Math (`stats_8d.py`, `spc_minitab_engine.py`, `msa_anova.py`), 100% TOC/Numeric-Fidelity file parsing (`intake_toc_and_context.py`), 4-Level Escalation (`escalation_evaluator.py`), SQE Wording Shield (`wording_audit_shield.py`), Risk Assessment v3.1 (`run_risk_agent.py`), or pure 2-sheet `.xlsx` + `Case_Backup_Handoff.md` generation (`export_8d_suite.py`), use **`chatgpt_projects/` (ChatGPT Projects + Code Interpreter)** or **`codex_cli/` (OpenAI Codex CLI)**.

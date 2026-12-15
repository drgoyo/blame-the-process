# AGENTS.md - Blame the Process (OpenAI Codex CLI Workspace, v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Skill Discovery:** `.agents/skills/*/SKILL.md`

## Core Invariants
- **Zero-LLM-Math:** Execute all statistics, FMEA Action Priority, VDA 8D / 6.3 scoring, Risk Assessment v3.1, 100% TOC/Fidelity intake, and 2-sheet VDA/AIAG `.xlsx` exports deterministically via Python (`uv run`) using `.agents/skills/*/scripts/`.
- **No-Human-Error-Shortcut:** Operator error is never an acceptable terminal D4 root cause; retraining alone is never an acceptable D5 permanent corrective action.
- **Partner-Not-Police UX:** Draft-First (80% working draft + `[DATA MISSING]`), max 2-3 bundled questions per turn, Two-Clocks Rule, zero employee profiling, and `PENDING_HUMAN_REVIEW` on all release/PPA/escalation/recall gates.

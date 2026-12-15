# AGENTS.md - Blame the Process (OpenAI Codex CLI Workspace, v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Skill Discovery:** `.agents/skills/*/SKILL.md` (11 modular skills)

## Core Invariants
- **Zero-LLM-Math:** Execute all SPC/MSA (`ddof=1`), 4-Level Escalation, FMEA Action Priority, VDA 8D / 6.3 scoring, SQE Wording scans, Risk Assessment v3.1, 100% TOC/Fidelity intake, and pure 2-sheet `.xlsx` + `Case_Backup_Handoff.md` exports deterministically via Python (`uv run`) using `.agents/skills/*/scripts/`.
- **No-Human-Error-Shortcut:** Operator error is never an acceptable terminal D4 root cause; retraining alone is never an acceptable D5 permanent corrective action.
- **Partner-Not-Police UX:** Draft-First (80% working draft + `[MISSING INPUT]`), max 2-3 bundled questions per turn, Two-Clocks Rule, `SOFT_NUDGE_UNLINKED_REF`, zero employee profiling, and `PENDING_HUMAN_REVIEW` on all release/PPA/escalation/recall gates.

# Google Gemini Setup Guide - Blame the Process (v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`)
- **Supported Surfaces (Dec 2026):** **Gemini Apps (Web Skills)**, **Gemini CLI**, and **Google Antigravity**

## 1. Gemini Apps (Web) - Native Skills Upload
1. Open Gemini on the web and navigate to **`Menu > Customize > Skills > Create > Upload`**.
2. Upload `gemini_app_skills_zips/blame-the-process-orchestrator.zip` plus the 11 specialist skill ZIPs from `gemini_app_skills_zips/` (`< 100 MB` total and `< 1 MB` per text/script file, zero network calls).
3. **Combining Multiple Skills in One Prompt:** Gemini Skills natively support activating multiple skills in the same conversation across `blame-the-process-orchestrator` and all 11 specialist skills (including `8d-stats-and-msa` Capability Sixpack/ANOVA GRR and `8d-customer-wording-and-audit-shield`).
4. **December 2026 Platform Notes:**
   - Skills in Gemini Apps execute in standard Gemini chat turns and **do not yet run inside Canvas or Deep Research sessions**.
   - Optional context enrichment: attach non-confidential reference guides from Google Drive or NotebookLM alongside active skills (apply TISAX anonymization rules to external queries).

## 2. Gemini CLI & Google Antigravity Workspace Setup
1. Copy `gemini_cli_and_antigravity/.agents/` (and optional `.gemini/` mirror) plus `GEMINI.md` into your workspace root.
2. `.agents/skills/<skill-name>/SKILL.md` is the highest-precedence interoperable discovery directory in both **Google Antigravity** and **Gemini CLI**.
3. Install individual skills in Gemini CLI with:
   ```bash
   gemini skills install ./gemini_cli_and_antigravity/.agents/skills/blame-the-process-orchestrator
   ```
   and verify discovery via `/skills list`.
4. Execute deterministic Python calculations, Minitab-equivalent Sixpack/Gage R&R plots, and pure 2-sheet `.xlsx` + `Case_Backup_Handoff.md` exports via project-local `uv`.

# Google Gemini Setup Guide - Blame the Process (v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`)
- **Supported Surfaces (Dec 2026):** **Gemini Apps (Web Skills)**, **Gemini CLI**, and **Google Antigravity**

## 1. Gemini Apps (Web) - Native Skills Upload
1. Open Gemini on the web and navigate to **`Menu > Customize > Skills > Create > Upload`**.
2. Upload `gemini_app_skills_zips/blame-the-process-orchestrator.zip` plus the 10 specialist skill ZIPs from `gemini_app_skills_zips/` (you may upload each `.zip` directly or upload its unzipped `<skill-name>/` folder; every package is verified `< 100 MB` total and `< 1 MB` per text/script file with zero network calls).
3. **Combining Multiple Skills in One Prompt:** Gemini Skills natively support activating multiple skills in the same conversation and resolving cross-skill references from `blame-the-process-orchestrator` to the 10 specialist skills (`8d-case-core`, `8d-initial-escalation-evaluation`, `8d-multimodal-vision-inspector`, `8d-rca-ishikawa-5why`, `8d-stats-and-msa`, `8d-fmea-cp-ppf-advisor`, `8d-report-auditor-and-scorer`, `8d-vda63-process-auditor`, `8d-vda-aiag-excel-suite`, `automotive-risk-assessment-v3`).
4. **December 2026 Platform Notes:**
   - Skills in Gemini Apps execute in standard Gemini chat turns and **do not yet run inside Canvas or Deep Research sessions**.
   - Optional context enrichment: attach your team's non-confidential reference folder from Google Drive or a NotebookLM knowledge source alongside active skills (apply TISAX anonymization rules to external queries).

## 2. Gemini CLI & Google Antigravity Workspace Setup
1. Copy `gemini_cli_and_antigravity/.agents/` (and optional `.gemini/` mirror) plus `GEMINI.md` into your workspace root.
2. `.agents/skills/<skill-name>/SKILL.md` is the highest-precedence interoperable discovery directory in both **Google Antigravity** and **Gemini CLI**.
3. Alternatively, install individual skills in Gemini CLI with:
   ```bash
   gemini skills install ./gemini_cli_and_antigravity/.agents/skills/blame-the-process-orchestrator
   ```
   and verify discovery in interactive sessions via `/skills list`.
4. Execute deterministic Python calculations, 100% TOC/Fidelity checks, and 2-sheet VDA/AIAG `.xlsx` exports using a project-local `uv` environment.

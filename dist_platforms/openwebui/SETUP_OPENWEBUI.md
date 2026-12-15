# Open WebUI Setup Guide (`>= v0.12.0`) - Blame the Process (v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md` + `references/`)
- **Target Platform:** Open WebUI `>= v0.12.0` (native `Workspace > Skills`, `Models`, `Knowledge`, and `Tools`)

## Step-by-Step Installation
1. **Flat Knowledge Base (`Workspace > Knowledge`):** Create a collection named `blame-the-process-kb` and upload all 25 flat files (`24` numbered `.md` guides + `00_kb_navigation_index.json`, `0` subfolders) from `knowledge_collection/` (never upload active claim files into shared Knowledge).
2. **Native Skills (`Workspace > Skills > Import`):** Import the 11 individual `<skill-name>.zip` files from `openwebui_skills_zips/` (or extract/import from `Blame_the_Process_OpenWebUI_Skills_Bulk.zip`). Open WebUI `v0.12.0+` indexes `SKILL.md` and `references/` automatically and enables `$skillname` invocation (e.g., `$8d-case-core`, `$8d-stats-and-msa`, `$8d-customer-wording-and-audit-shield`).
3. **Assistant Model (`Workspace > Models > Import`):** Import `openwebui_model_export.json`, select a multimodal vision + tool-calling base model, and link `blame-the-process-kb` + the 11 imported skills.
4. **Optional Deterministic Python Tool Bridge (`Workspace > Tools`):** If running without a Jupyter Code Interpreter backend, create a tool from `openwebui_tools/blame_the_process_code_bridge.py` (`Tools` + `Valves`).
5. **Full Code Interpreter Execution:** When Jupyter Code Interpreter is enabled, execute the 22 bundled `scripts/*.py` engines for 100% TOC/Fidelity parsing, Capability Sixpack/Gage R&R PNGs, and pure 2-sheet `.xlsx` + `Case_Backup_Handoff.md` generation.

# Open WebUI Setup Guide (`>= v0.12.0`) - Blame the Process (v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md` + `references/`)
- **Target Platform:** Open WebUI `>= v0.12.0` (native `Workspace > Skills`, `Models`, `Knowledge`, and `Tools`)

## Step-by-Step Installation
1. **Knowledge Base (`Workspace > Knowledge`):** Create a collection named `blame-the-process-kb` and upload all 20 `.md` files plus `00_kb_navigation_index.json` from `knowledge_collection/` (never upload active claim files into shared Knowledge).
2. **Native Skills (`Workspace > Skills > Import`):** Import the 10 individual `<skill-name>.zip` files from `openwebui_skills_zips/` (or extract/import from `Blame_the_Process_OpenWebUI_Skills_Bulk.zip`). Open WebUI `v0.12.0+` indexes `SKILL.md` and the `references/` tree automatically and enables `$skillname` invocation (e.g., `$8d-case-core`, `$automotive-risk-assessment-v3`).
3. **Assistant Model (`Workspace > Models > Import`):** Import `openwebui_model_export.json`, select your preferred multimodal vision + tool-calling base model (e.g., via OpenRouter, enterprise gateway, or local Ollama), and link `blame-the-process-kb` + the 10 imported skills.
4. **Optional Deterministic Python Tool Bridge (`Workspace > Tools`):** If your Open WebUI instance runs without a Jupyter Code Interpreter backend, create a new tool from `openwebui_tools/blame_the_process_code_bridge.py` (`Tools` + `Valves`) to keep `c=0` sampling, AIAG-VDA 2019 Action Priority (`H`/`M`/`L`), 12-column VDA 8D scoring, and D0-D3 Precautionary Escalation 100% deterministic.
5. **Full Code Interpreter Execution:** When Jupyter Code Interpreter is enabled in Open WebUI, execute the bundled `scripts/*.py` engines for 100% TOC/Fidelity parsing and 2-sheet VDA/AIAG `.xlsx` generation.

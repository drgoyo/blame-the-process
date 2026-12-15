# LibreChat Setup Guide - Blame the Process (v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io`
- **Target Platform:** LibreChat `>= v0.8.8` (recommended `v0.8.9+` with ClickHouse Code Interpreter & Stateful Conversation Workspace `/mnt/data`)

## Step-by-Step Deployment
1. **Agent Instructions:** Copy the XML prompt body below the second `---` in `01_prompts/00_main_blame_the_process_system_prompt.md` into **Agent Builder -> Instructions** and save.
2. **7 Native Capabilities:** Enable `Calculator`, `Wolfram`, `Code Interpreter` (Stateful Conversation Workspace `/mnt/data`), `File Search`, `Web Search`, `ask_user_question`, and `Artifacts`.
3. **File Search Knowledge Base:** Upload all 20 `.md` files plus `00_kb_navigation_index.json` from `02_file_search_kb/` into **File Search** (never upload `.xlsx` templates or live case files into File Search).
4. **10 Modular `agentskills.io` Skills:** Upload the 10 individual `<skill-name>.zip` archives from `03_librechat_skills/` (or `blame-the-process-all-in-one-skill.zip` if restricted to a single slot) under **Skills** and bind them to the agent.
5. **Optional Hooks:** Attach companion skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) and optional subagent `Internal Spec RAG` (`01_prompts/subagent_handoff_contracts.json`, `share_files: false`).
6. **Smoke Tests:** Follow `04_evals_and_setup/DEPLOYMENT_CHECKLIST.md`.

# LibreChat Setup Guide - Blame the Process (v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Standard:** `agentskills.io`
- **Target Platform:** LibreChat `>= v0.8.8` (recommended `v0.8.9+` with ClickHouse Code Interpreter & Stateful Conversation Workspace `/mnt/data`)

## Step-by-Step Deployment
1. **Agent Instructions:** Copy the XML prompt body below the second `---` in `01_prompts/00_main_blame_the_process_system_prompt.md` (`Prompt v3.5.0`, verified `<= 2,800` `o200k_base` tokens) into **Agent Builder -> Instructions** and save.
2. **7 Native Capabilities:** Enable `Calculator`, `Wolfram`, `Code Interpreter` (Stateful Conversation Workspace `/mnt/data`), `File Search`, `Web Search`, `ask_user_question`, and `Artifacts` (keep external artifact sharing disabled until TISAX check).
3. **Flat File Search Knowledge Base (`0` Subfolders):** Select all 25 flat files (`24` numbered `.md` guides + `00_kb_navigation_index.json`) in `02_file_search_kb/` in a single multi-select upload into **File Search** (never upload `.xlsx` templates or live case files into File Search).
4. **11 Modular `agentskills.io` Skills:** Upload the 11 individual `<skill-name>.zip` archives from `03_librechat_skills/` (or `blame-the-process-all-in-one-skill.zip` if restricted to a single slot) under **Skills** and bind them to the agent.
5. **Optional Hooks & Subagent:** Attach optional companion skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) and optional read-only `spec-research-subagent` (`01_prompts/subagent_handoff_contracts.json`, `share_files: false`, `attachments_forwarded: false`).
6. **Regular Chat Practice & Backup Resilience:** Use a regular persistent chat (rather than Temporary Chat) for multi-day 8D investigations; every 8D Excel export automatically generates `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` for instant resume or cross-agent handoff.

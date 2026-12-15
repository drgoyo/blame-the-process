# OpenAI Setup Guide - Blame the Process (v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`)
- **Supported Surfaces (Dec 2026):** **ChatGPT Projects + Code Interpreter** (recommended for full Python/Excel execution), **ChatGPT Plugins / Skills**, and **OpenAI Codex CLI**

## Option A (Recommended for Full Python & Excel Execution): ChatGPT Projects
1. Create a new **ChatGPT Project** named `Blame the Process - 8D & Risk Assistant`.
2. Paste the contents of `chatgpt_projects/project_instructions.md` (`4885` chars, verified `<= 7,800`) into **Project Instructions**.
3. Upload all `7` files from `chatgpt_projects/project_files/` (`5` consolidated KB Markdown bundles, `00_kb_navigation_index.json`, and `blame_the_process_toolkit.zip`) into **Project Files**.
4. Ensure **Code Interpreter / Data Analysis** is enabled so ChatGPT automatically unpacks `blame_the_process_toolkit.zip` into `/mnt/data/toolkit/` and executes all 17 deterministic scripts and 5 VDA/AIAG `.xlsx` templates.

## Option B: ChatGPT Plugins / Skills (`SKILL.md` Bundles)
1. Upload the individual skill ZIPs from `chatgpt_skills_and_plugin/skills_zips/` (or import `chatgpt_skills_and_plugin/plugin_bundle/`) using **`@plugin-creator`** or Workspace Admin **`Upload plugin`**.
2. Review `chatgpt_skills_and_plugin/plugin_bundle/plugin_manifest_notes.md`: because Standard Chat / Instant does not execute Python scripts bundled inside installed plugins (Dec 2026), use ChatGPT Projects (Option A) or Codex CLI (Option C) whenever deterministic Python statistics or `.xlsx` generation is required.

## Option C: OpenAI Codex CLI (`.agents/skills/` + `AGENTS.md`)
1. Copy `codex_cli/AGENTS.md` and `codex_cli/.agents/` into your repository root.
2. Codex CLI discovers all 10 modular skills automatically (`1758` combined description chars, verified `<= 2,200` against Codex's 8,000-char catalog ceiling) and runs bundled scripts locally via `uv`.

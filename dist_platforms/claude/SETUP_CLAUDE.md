# Anthropic Claude Setup Guide - Blame the Process (v1.2.0)

- **Author:** `David Oertel` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`, all descriptions verified `<= 200` chars)
- **Supported Surfaces (Dec 2026):** **Claude.ai Custom Skills**, **Claude Projects**, and **Claude Code**

## 1. Enable Code Execution & Upload Custom Skills on Claude.ai
1. In Claude settings, enable **Code execution and file creation** (and **Artifacts**).
2. Open **`Customize > Plugins > Skills`** (or `Settings > Capabilities > Skills`) and click **`Add > Upload`**.
3. Upload `claude_skills_zips/blame-the-process-orchestrator.zip` and the 10 specialist skill ZIPs from `claude_skills_zips/`.
   - Every ZIP is verified against Anthropic's upload contract: `<skill-name>/SKILL.md` at archive root, `name == folder` (`<= 64` chars, zero reserved vendor tokens), YAML `description <= 200` characters, `SKILL.md` `<= 500` lines, and clean `scripts/` + `references/`.

## 2. Configure a Claude Project (Optional Persistent Knowledge)
1. Create a new **Claude Project** and paste `claude_project/claude_project_instructions.md` into **Project Instructions**.
2. Upload all 6 files from `claude_project/knowledge_files/` (`00_kb_navigation_index.json` + 5 consolidated Markdown KB bundles) into **Project Knowledge**.

## 3. Install in Claude Code (`.claude/skills/` + `CLAUDE.md`)
1. Copy `claude_code/CLAUDE.md` and `claude_code/.claude/` into your project root.
2. Claude Code automatically loads `.claude/skills/<skill-name>/SKILL.md` on demand and executes the bundled Python engines via local `uv`.

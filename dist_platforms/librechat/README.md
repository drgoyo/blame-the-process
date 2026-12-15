# Blame the Process — Canonical Distribution Core (`dist_librechat/`, v1.2.0)

- **Author:** David Oertel | **License:** MIT | **Standard:** `agentskills.io` (`SKILL.md`, descriptions `<= 200` chars)
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9+` (Stateful Conversation Workspace `/mnt/data`)
- **Multi-Platform Output:** Compiled into 5 platform distributions under [`../dist_platforms/`](../dist_platforms/) (`librechat`, `gemini`, `openai`, `claude`, `openwebui`) via `scripts_factory/06_build_multiplatform_releases.py`.

## Quick File-to-Tool Deployment Map (LibreChat)

| Package Folder | Upload Destination in LibreChat | Notes |
| :--- | :--- | :--- |
| `01_prompts/00_main_blame_the_process_system_prompt.md` | Agent Builder -> Instructions | Paste ONLY prompt body below second `---` (`2,188` body / `2,121` XML tokens). |
| `02_file_search_kb/` (`20` `.md` + `00_kb_navigation_index.json`) | Agent Builder -> File Search (`pgvector`) | Method/standard guides only — NEVER active case files or `.xlsx` templates. |
| `03_librechat_skills/*.zip` (`10` ZIPs or All-in-One ZIP) | LibreChat -> Skills | Assign all 10 modular `agentskills.io` ZIPs (`17` Python scripts incl. 100% TOC/Fidelity/Ledger). |
| `04_evals_and_setup/` | Setup Guides, Checklist & Pytest Suite | Follow `DEPLOYMENT_CHECKLIST.md` + `librechat_setup_guide.yaml`. |
| `05_management_presentation/` | Executive Slide Input (`.json`) | 12-slide management overview deck ready for `.pptx` rendering. |

For Google Gemini, OpenAI, Anthropic Claude, and Open WebUI setup instructions, see the repository root [`README.md`](../README.md).

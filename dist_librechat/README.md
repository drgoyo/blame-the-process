# Blame the Process — Canonical Distribution Core (`dist_librechat/`, v1.5.0)

- **Author:** `drgoyo` | **License:** `MIT` | **Standard:** `agentskills.io` (`SKILL.md`, descriptions `<= 200` chars with `"Do not use for..."`)
- **Prompt Version:** `v3.5.0` (`2,795` `o200k_base` runtime body tokens, verified `<= 2,800` with Top-30% primacy & static CAPC prefix)
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9+` (Stateful Conversation Workspace `/mnt/data`)
- **Multi-Platform Output:** Compiled into 5 platform distributions under [`../dist_platforms/`](../dist_platforms/) (`librechat`, `gemini`, `openai`, `claude`, `openwebui`) via `scripts_factory/06_build_multiplatform_releases.py`.

## Quick File-to-Tool Deployment Map (LibreChat)

| Package Folder | Upload Destination in LibreChat | Notes |
| :--- | :--- | :--- |
| `01_prompts/00_main_blame_the_process_system_prompt.md` | Agent Builder -> Instructions | Paste ONLY prompt body below second `---` (`2,795` `o200k_base` tokens `<= 2,800`). |
| `02_file_search_kb/` (`24` flat `.md` + `00_kb_navigation_index.json`) | Agent Builder -> File Search (`pgvector`) | Single flat folder (`0` subfolders) for one-shot multi-select upload — NEVER active case files or `.xlsx` templates. |
| `03_librechat_skills/*.zip` (`11` ZIPs or All-in-One ZIP) | LibreChat -> Skills | Assign all 11 modular `agentskills.io` ZIPs (`22` Python scripts incl. 100% TOC/Fidelity, Minitab SPC/MSA, 4-Level Escalation, SQE Wording Shield, Pure 2-Sheet Excel + `Case_Backup_Handoff.md`). |
| `04_evals_and_setup/` | Setup Guides, Checklist & Pytest Suite | Follow `DEPLOYMENT_CHECKLIST.md` + `librechat_setup_guide.yaml`. |
| `05_management_presentation/` | Executive Slide Input (`.json`) | 12-slide management overview deck ready for `.pptx` rendering. |

For Google Gemini, OpenAI, Anthropic Claude, and Open WebUI setup instructions, see the repository root [`README.md`](../README.md).

# Blame the Process — Distribution Package (`dist_librechat/`, v1.1.0)

- **Author:** David Oertel | **License:** MIT
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9+` (Stateful Conversation Workspace `/mnt/data`)

## Quick File-to-Tool Deployment Map

| Package Folder | Upload Destination in LibreChat | Notes |
| :--- | :--- | :--- |
| `01_prompts/00_main_blame_the_process_system_prompt.md` | Agent Builder -> Instructions | Paste ONLY prompt body below second `---` (`2,188` body / `2,121` XML tokens). |
| `02_file_search_kb/` (`20` `.md` + `00_kb_navigation_index.json`) | Agent Builder -> File Search (`pgvector`) | Method/standard guides only — NEVER active case files or `.xlsx` templates. |
| `03_librechat_skills/*.zip` (`10` ZIPs or All-in-One ZIP) | LibreChat -> Skills | Assign all 10 modular ZIPs (`17` Python scripts incl. 100% TOC/Fidelity/Ledger). |
| `04_evals_and_setup/` | Setup Guides, Checklist & Pytest Suite | Follow `DEPLOYMENT_CHECKLIST.md` + `librechat_setup_guide.yaml`. |
| `05_management_presentation/` | Executive Slide Input (`.json`) | 12-slide management overview deck ready for `.pptx` rendering. |

For complete architecture, end-to-end 8D workflow, and local `uv` setup instructions, see the repository root [`README.md`](../README.md).

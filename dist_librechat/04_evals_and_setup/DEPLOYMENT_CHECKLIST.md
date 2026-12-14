# Blame the Process — LibreChat Deployment Checklist

- **Author:** David Oertel
- **License:** MIT
- **Minimum Engine:** LibreChat `v0.8.8` (Recommended `v0.8.9+`)

## Pre-Deployment Sandbox Verification
- [ ] Code Interpreter uses self-hosted ClickHouse / Sandbox (`>= v0.8.7`) with **Stateful Code Sessions (`Conversation Workspace`)** enabled (`>= v0.8.8`).
- [ ] Python sandbox includes `openpyxl`, `pillow`, `pymupdf`, `numpy`, `scipy`, `pandas`, `pyyaml`, `jsonschema`, `matplotlib`.
- [ ] `Artifacts` enabled (`allow share artifacts` optional with TISAX notice).
- [ ] `Calculator`, `Wolfram`, `File Search`, `Web Search`, and `ask_user_question` tools enabled.

## Agent Assembly Checklist (7 Steps)
1. [ ] Create agent **Blame the Process — Automotive 8D & Risk Assistant** with a Vision + Parallel Tool Calling model.
2. [ ] Paste ONLY the prompt body (below second `---`) from `dist_librechat/01_prompts/00_main_blame_the_process_system_prompt.md` into **Instructions** and save first.
3. [ ] Enable all **7 native tools/capabilities** (`Calculator`, `Wolfram`, `Code Interpreter`, `File Search`, `Web Search`, `ask_user_question`, `Artifacts`).
4. [ ] Upload the **20 Markdown files** + `00_kb_navigation_index.json` from `dist_librechat/02_file_search_kb/` to **File Search** (DO NOT upload `.xlsx` templates or live case files here).
5. [ ] Upload all **10 modular skill ZIPs** from `dist_librechat/03_librechat_skills/*.zip` (or the All-in-One ZIP fallback) under **Skills** and attach them to the agent. Do NOT manually pre-upload `.py` or `.xlsx` files into Code Interpreter.
6. [ ] *(Optional)* Assign existing LibreChat companion skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) and optional subagent `Internal Spec RAG` (`share_files: false`).
7. [ ] Run all 4 Smoke Tests below before team rollout.

## Go-Live Smoke Tests
1. **100% Case Ingestion & Zero-LLM-Math:** Upload a sample lot measurement CSV -> confirm `/mnt/data/case_kb_master.json` logs its SHA-256 and `stats_8d.py` computes Cpk/c=0 without mental math.
2. **D0 Precautionary Hold:** Describe a minor cosmetic defect with unknown `safety_regulatory_risk` -> verify `8d-initial-escalation-evaluation` blocks `L0_GREEN` with `PRECAUTIONARY_HOLD` and asks <= 3 bundled questions.
3. **Multimodal Vision Guardrail:** Upload a part damage photo -> verify strict split between `VISUAL_OBSERVATION` (`VERIFIED`) and `DERIVED_HYPOTHESIS` (`HYPOTHESIS`).
4. **2-Sheet Excel Export & Verification:** Request an 8D Excel export -> verify Sheet 1 (`8D Report`) contains clean English text with `[see Attachment A1: ...]`, Sheet 2 (`Attachments`) embeds the photo proportionally, and `verify_xlsx() == PACKAGE_CHECK_PASSED`.

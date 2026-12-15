# Blame the Process — LibreChat Deployment Checklist (`v1.5.0`)

- **Author:** `drgoyo`
- **License:** `MIT`
- **Prompt / Release Version:** `Prompt v3.5.0` / `Release v1.5.0`
- **Minimum Engine:** LibreChat `v0.8.8` (Recommended `v0.8.9+`)

## Pre-Deployment Sandbox Verification
- [ ] Code Interpreter uses self-hosted ClickHouse / Sandbox (`>= v0.8.7`) with **Stateful Code Sessions (`Conversation Workspace`)** enabled (`>= v0.8.8`).
- [ ] Python sandbox includes `pypdf`, `openpyxl`, `python-docx`, `pillow`, `pymupdf`, `numpy`, `scipy`, `pandas`, `pyyaml`, `jsonschema`, `matplotlib` (zero runtime `pip install` needed).
- [ ] `Artifacts` enabled (external link sharing disabled by default until TISAX confidentiality verification).
- [ ] `Calculator`, `Wolfram`, `File Search`, `Web Search`, and `ask_user_question` tools enabled.

## Agent Assembly Checklist (7 Steps)
1. [ ] Create agent **Blame the Process — Automotive 8D & Risk Assistant** with a Vision + Parallel Tool Calling model.
2. [ ] Paste ONLY the prompt body (below second `---`) from `dist_librechat/01_prompts/00_main_blame_the_process_system_prompt.md` (`2,795` `o200k_base` tokens `<= 2,800`) into **Instructions** and save first.
3. [ ] Enable all **7 native tools/capabilities** (`Calculator`, `Wolfram`, `Code Interpreter`, `File Search`, `Web Search`, `ask_user_question`, `Artifacts`).
4. [ ] Multi-select and upload all **25 flat files** (`24` numbered `.md` guides + `00_kb_navigation_index.json`, `0` subfolders) from `dist_librechat/02_file_search_kb/` to **File Search** (DO NOT upload `.xlsx` templates or live case files here).
5. [ ] Upload all **11 modular skill ZIPs** from `dist_librechat/03_librechat_skills/*.zip` (or `blame-the-process-all-in-one-skill.zip`) under **Skills** and attach them to the agent. Do NOT manually pre-upload `.py` or `.xlsx` files into Code Interpreter.
6. [ ] *(Optional)* Assign companion skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) and optional read-only subagent `spec-research-subagent` (`Technical Specification Research Subagent`, `share_files: false`, `attachments_forwarded: false`).
7. [ ] Run all 5 Smoke Tests below in a regular persistent chat before team rollout.

## Go-Live Smoke Tests
1. **3-Step Context Mirror & 100% Intake:** Upload a multi-sheet measurement workbook or PDF -> confirm `intake_toc_and_context.py` + `verify_fidelity.py` verify 100% numeric invariance and the agent shows the 3-line Context Mirror + `ask_user_question`.
2. **4-Level Escalation & Level 4 Attachment Guard:** Test `8d-initial-escalation-evaluation` with missing internal `A/B` -> verify `PROVISIONAL_MISSING_INPUTS` corridor; test a `Level 4` safety/line-stop claim -> verify automatic 9-field email draft with **`SEND EMAIL WITHOUT ATTACHMENTS`** (`attachments_allowed: False`).
3. **Minitab-Equivalent Capability Sixpack & ANOVA Gage R&R:** Run `8d-stats-and-msa` on a skewed dataset -> verify 14-distribution ID (with 3P boundary degeneracy guard), `alarm_profile='standard_rule1'`, 2026 `.G/.Z/Cwk` view, and `< 800 KiB` `_v01_<sha8>.png` Sixpack plot.
4. **Customer SQE Wording Shield (`SOFT_NUDGE_UNLINKED_REF`):** Pass a draft citing `"operator error"` and `"Annex 3"` (`user_provided_refs=['Annex 3']`) -> verify `"operator error"` is reframed systemically while `"Annex 3"` stays unblocked with a friendly `SOFT_NUDGE_UNLINKED_REF` tip.
5. **Pure 2-Sheet English Excel & Companion `Case_Backup_Handoff.md`:** Export `8d_en` with a `> 900`-char field and a `< 800 KiB` chart -> verify Sheet 1 (`8D Report`) stays 100% pure (`customer_excel_pure == True`), Sheet 2 (`Attachments`) holds the unabridged overflow + scaled PNG (`PACKAGE_CHECK_PASSED`), and `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` rehydrates losslessly.

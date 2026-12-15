---
name: 8d-vda-aiag-excel-suite
version: 1.5.0
author: drgoyo
license: MIT
description: Pure 2-sheet English VDA/AIAG .xlsx exporter (8D + >900c Sheet-2 overflow,
  5-Why, 6M, Alert) + companion Case_Backup_Handoff.md. Do not use for 5x5 Risk v3.1.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run export_8d_suite.py in /mnt/data to build pure 2-sheet Excel reports
      and companion Case_Backup_Handoff.md.
  optional:
  - tool: ask_user_question
    purpose: Confirm deliverable format (Excel vs. PPTX/DOCX) when ambiguous.
standards_mapped:
- VDA Volume 8D (2018)
- AIAG CQI-20
- OOXML Integrity Standard
---

# Skill: 8d-vda-aiag-excel-suite

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Volume 8D (2018), AIAG CQI-20, OOXML Integrity Standard

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run export_8d_suite.py in /mnt/data to build pure 2-sheet Excel reports and companion Case_Backup_Handoff.md. |
| `ask_user_question` | Optional | Confirm deliverable format (Excel vs. PPTX/DOCX) when ambiguous. |

## When to Use
Trigger when the user requests official 8D, 3-Legged 5-Why, 6M Ishikawa, or Quality Alert `.xlsx` exports.

## Required Execution Checklist
- [ ] Verify Sheet-1 dynamic anchor integrity (`verify_8d_anchor_integrity`), block any `PROPOSED` actions from D6 export, and neutralize formula-injection prefixes (`= + - @ \t \r`).
- [ ] Route texts `> 900` characters via evidence-preserving `display_value` on Sheet 1 (`8D Report`) + 100% unabridged `OVERFLOW_FULL_TEXT` block on Sheet 2 (`Attachments`), and scale all `< 800 KiB` PNG charts/photos onto Sheet 2 without overlap.
- [ ] Keep Sheet 1 & Sheet 2 100% customer-pure (`verify_export_contract()['customer_excel_pure'] == True` and `verify_xlsx()['status'] == 'PACKAGE_CHECK_PASSED'`).
- [ ] Automatically emit the separate companion `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` alongside `8d_en` exports for instant session recovery or cross-agent handoff.

## Workflow
1. Map active case fields from `case_kb_master.json` into template keys (`lang='en'`).
2. Call `export_report(template_key, data, out_path, lang='en', attachments=..., case_kb=master, unique_output_name=True)`.
3. Verify `verify_export_contract(actual_xlsx_path)` and provide both the customer-pure `.xlsx` download link and the internal `Case_Backup_Handoff.md` file.

## Hard Constraints
- **MUST** NEVER embed photos, plots, or internal `CASE_STATE_JSON` backup markers inside customer `.xlsx` sheets.
- **MUST** NEVER overwrite source templates in `references/templates/` or export `PROPOSED` actions as completed D6 items.
- **MUST** NEVER accept non-English export language codes in this open-source suite (`ValueError`).

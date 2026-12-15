---
name: 8d-vda-aiag-excel-suite
version: 1.2.0
author: David Oertel
license: MIT
description: English VDA/AIAG .xlsx report generator (2-sheet 8D Report + Attachments
  with proportional PNGs, 3-Legged 5-Why, 6M Ishikawa, Quality Alert) verified via
  OOXML verify_xlsx().
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run export_8d_suite.py in /mnt/data to build and OOXML-verify Excel outputs.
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
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Volume 8D (2018), AIAG CQI-20, OOXML Integrity Standard

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run export_8d_suite.py in /mnt/data to build and OOXML-verify Excel outputs. |
| `ask_user_question` | Optional | Confirm deliverable format (Excel vs. PPTX/DOCX) when ambiguous. |

## When to Use
Trigger when the user requests official 8D, 5-Why, 6M Ishikawa, or Quality Alert `.xlsx` exports.

## Required Execution Checklist
- [ ] Confirm export language is strictly `'en'` (`export_report(..., lang='en')`).
- [ ] Route all structured text to Sheet 1 (`8D Report`) and all visual attachments/plots strictly to Sheet 2 (`Attachments`).
- [ ] Verify automatic `[see Attachment A1: ...]` cross-references and proportional non-overlapping PNG scaling.
- [ ] Confirm `verify_xlsx()['status'] == 'PACKAGE_CHECK_PASSED'` and zero `#NAME?`/`#REF!`/`#VALUE!` errors.

## Workflow
1. Map active case fields from `/mnt/data/case_kb_master.json` into template keys.
2. Call `export_report(template_key, data, out_path, lang='en', attachments=...)` (never overwrite template path).
3. Provide the generated `.xlsx` download path along with the `PACKAGE_CHECK_PASSED` verification status.

## Hard Constraints
- **MUST** NEVER overlay photos or plots onto Sheet 1 (`8D Report`) or break Sheet 2 formula links.
- **MUST** NEVER overwrite source templates in `references/templates/` (No-Same-Filename-Overwrite).
- **MUST** NEVER accept non-English export language codes in this open-source suite (`ValueError`).

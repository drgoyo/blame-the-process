---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "ISO 31000"
  - "VDA PSCR"
retrieval_tags:
  - quantity-separation
  - reexport-xlsx
  - verify-xlsx
  - pending-human-review
---

# Risk Assessment Quantity Separation, Spreadsheet Integrity & CLI Operations

## Strict Separation of Three Quantity Concepts
Never conflate these three distinct quantity fields inside `case_kb_master.json` or `run_risk_agent.py`:
1. `case.quantity`: Optional customer complaint or sample quantity from claim header — NOT automatically equal to total suspect population N0.
2. `chain.reference_quantity`: Production or field volume used to project expected defective units in Module 2 conditional chains — NOT automatically equal to N0.
3. `case.n0`: Total suspect production population exclusively for Module 3 containment mass balance. Missing quantities MUST remain `null` / `UNKNOWN`, never defaulted to `0`.

## Deterministic CLI Execution, OOXML Verification & Re-Export
- Execution: Run `run_risk_agent.py --input payload.json --output-dir out/ --template Automotive_Risk_Assessment_Template_EN.xlsx`.
- No Overwrite & Verify: Every generated workbook passes standalone `verify_xlsx() == PACKAGE_CHECK_PASSED`, preserves template formatting, and stamps `approval_status = PENDING_HUMAN_REVIEW`, `release_decision = NOT_PERFORMED`, and `recall_decision = NOT_PERFORMED`.
- Re-Export Support: Use `--reexport-xlsx <existing.xlsx> --reexport-output <clean.xlsx>` to verify or regenerate clean OOXML workbooks cleanly.

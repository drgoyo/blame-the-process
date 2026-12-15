<!-- NAV_MAP_START -->
# 4-Module Automotive Risk Assessment v3.1, 5x5 Scales, Wilson Cap & VDA PSCR
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0` | **Source Docs:** `3`

| Unit ID | Topic | Lines | ~Tokens |
| --- | --- | --- | --- |
| `kb:sec_01` | 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR) | `L12-L23` | ~462 |
| `kb:sec_02` | Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers | `L24-L35` | ~397 |
| `kb:sec_03` | Risk Assessment Quantity Separation, Spreadsheet Integrity & CLI Operations | `L36-L49` | ~369 |
<!-- NAV_MAP_END -->

## [UNIT:kb:sec_01] 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR) (`01_automotive_risk_assessment_methodology.md`)
# 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR)

## Four Independent Modules (No Quantity Lock on Modules 1 & 2)
The automotive-risk-assessment-v3 engine integrates cleanly into D0, D2, D3, and D5 without blocking early analysis when lot quantities are unknown:
1. Module 1 — general_risk (5x5 Matrix, works WITHOUT quantities/N0): Evaluates Probability (1-5) x Severity (1-5) across 4 dimensions: People, Product Function, Customer Production, and Legal-Compliance. Risk bands: 1-4 LOW, 5-9 MEDIUM, 10-15 HIGH, 16-25 VERY_HIGH.
2. Module 2 — probability (Conditional Probability Chains, works WITHOUT N0): Multiplies validated observed rates where detection efficiency eta enters once as escape rate (1 - eta). GUARDRAIL: FMEA S/O/D scores (1-10) are ordinal ranks only (`FMEA_ORDINAL_ONLY`) and NEVER valid probabilities.

## Module 3 (Containment Mass Balance) & Module 4 (Wilson Detection Model)
3. Module 3 — containment (Disjoint Inventory Balance): Active when suspect population N0 and disjoint inventory nodes are provided. Overcount (`accounted > N0`) raises a hard error. Blocked/quarantined stock remains suspect until `verified=true` with a valid disposition reference. Unallocated arithmetic remainder is flagged for investigation, NOT assumed to be field exposure.
4. Module 4 — detection_model (Cohort Cascade with 95% Wilson Lower Bound): Inspection stations receive detection credit `eta_used` ONLY when `validated=true`, `representative=true`, `conditional_validated=true`, and challenge-trial counts `(k, n)` exist. Effective credit is capped at `min(eta_claim, one_sided_95pct_wilson_lower(k, n))` — even 100/100 trials yield ~0.973, never 1.00.
<!-- UNIT_END:kb:sec_01 -->
## [UNIT:kb:sec_02] Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers (`02_severity_probability_scales_and_pscr_triggers.md`)
# Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers

## 5x5 Severity (1-5) & Probability (1-5) Scale Definitions
- Probability Scale (1-5): 1 = Rarely (isolated/exceptional event), 2 = Improbably (unlikely under normal process control), 3 = Possible (occasional recurrence plausible), 4 = Probably (frequent/expected without intervention), 5 = Certainly (systematic/certain occurrence).
- Severity Scale (1-5 across People, Product Function, Customer Production, Legal-Compliance): 1 = Negligible/Cosmetic, 2 = Minor nuisance or minor rework, 3 = Moderate functional degradation or OEM sorting disruption, 4 = Major loss of function / OEM line stop / reversible injury risk, 5 = Critical safety hazard / severe injury / regulatory non-compliance / field recall trigger.

## PSCR Escalation Rules & Mandatory Human Sign-Off
- High / Very-High People or Legal-Compliance Gate: Whenever `People` or `Legal-Compliance` reaches HIGH (10-15) or VERY_HIGH (16-25), the assistant MUST trigger immediate Product Safety & Conformity Representative (PSCR) escalation involving Plant Management and Corporate Quality & PSCR.
- Medium Review Gate: At MEDIUM (5-9) on People or Legal-Compliance, documented safety engineering review is mandatory before D3/D5 sign-off.
- Zero Unverified Safety Clearance: Claiming 'No safety impact' without a documented safety assessment reference triggers `SAFETY_CLAIM_UNVERIFIED`.
<!-- UNIT_END:kb:sec_02 -->
## [UNIT:kb:sec_03] Risk Assessment Quantity Separation, Spreadsheet Integrity & CLI Operations (`03_risk_assessment_operational_rules.md`)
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
<!-- UNIT_END:kb:sec_03 -->

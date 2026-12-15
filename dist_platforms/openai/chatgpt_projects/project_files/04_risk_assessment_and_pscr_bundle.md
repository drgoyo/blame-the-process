<!-- NAV_MAP_START -->
# 4-Module Automotive Risk Assessment v3.1, 4-Level Escalation Matrix & VDA PSCR
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0` | **Source Docs:** `4`

| Unit ID | Topic | Lines | ~Tokens |
| --- | --- | --- | --- |
| `kb:sec_01` | 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR) | `L13-L24` | ~468 |
| `kb:sec_02` | Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers | `L25-L36` | ~398 |
| `kb:sec_03` | Risk Assessment Quantity Separation, Spreadsheet Integrity & CLI Operations | `L37-L50` | ~369 |
| `kb:sec_04` | 4-Level Automotive Complaint Escalation Matrix (Level 0-4) & Notification Protocol | `L51-L72` | ~915 |
<!-- NAV_MAP_END -->

## [UNIT:kb:sec_01] 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR) (`51_automotive_risk_assessment_methodology.md`)
# 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR)

## Four Independent Modules (No Quantity Lock on Modules 1 & 2)
The `automotive-risk-assessment-v3` engine integrates cleanly into D0, D2, D3, and D5 without blocking early analysis when lot quantities are unknown:
1. Module 1 — `general_risk` (5x5 Matrix, works WITHOUT quantities/N0): Evaluates Probability (1-5) x Severity (1-5) across 4 dimensions: People, Product Function, Customer Production, and Legal-Compliance. Risk bands: 1-4 `LOW`, 5-9 `MEDIUM`, 10-15 `HIGH`, 16-25 `VERY_HIGH`.
2. Module 2 — `probability` (Conditional Probability Chains, works WITHOUT N0): Multiplies validated observed rates where detection efficiency `eta` enters once as escape rate `(1 - eta)`. GUARDRAIL: FMEA S/O/D scores (1-10) are ordinal ranks only (`FMEA_ORDINAL_ONLY`) and NEVER valid probabilities.

## Module 3 (Containment Mass Balance) & Module 4 (Wilson Detection Model)
3. Module 3 — `containment` (Disjoint Inventory Balance): Active when suspect population N0 and disjoint inventory nodes are provided. Overcount (`accounted > N0`) raises a hard error. Blocked/quarantined stock remains suspect until `verified=true` with a valid disposition reference. Unallocated arithmetic remainder is flagged for investigation, NOT assumed to be field exposure.
4. Module 4 — `detection_model` (Cohort Cascade with 95% Wilson Lower Bound): Inspection stations receive detection credit `eta_used` ONLY when `validated=true`, `representative=true`, `conditional_validated=true`, and challenge-trial counts `(k, n)` exist. Effective credit is capped at `min(eta_claim, one_sided_95pct_wilson_lower(k, n))` — even 100/100 trials yield ~0.973, never 1.00.
<!-- UNIT_END:kb:sec_01 -->
## [UNIT:kb:sec_02] Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers (`52_severity_probability_scales_and_pscr_triggers.md`)
# Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers

## 5x5 Severity (1-5) & Probability (1-5) Scale Definitions
- Probability Scale (1-5): 1 = Rarely (isolated/exceptional event), 2 = Improbably (unlikely under normal process control), 3 = Possible (occasional recurrence plausible), 4 = Probably (frequent/expected without intervention), 5 = Certainly (systematic/certain occurrence).
- Severity Scale (1-5 across People, Product Function, Customer Production, Legal-Compliance): 1 = Negligible/Cosmetic, 2 = Minor nuisance or minor rework, 3 = Moderate functional degradation or customer sorting disruption, 4 = Major loss of function / customer line stop / reversible injury risk, 5 = Critical safety hazard / severe injury / regulatory non-compliance / field recall trigger.

## PSCR Escalation Rules & Mandatory Human Sign-Off
- High / Very-High People or Legal-Compliance Gate: Whenever `People` or `Legal-Compliance` reaches `HIGH` (10-15) or `VERY_HIGH` (16-25), trigger immediate Product Safety & Conformity Representative (PSCR) escalation involving Operations Management and Corporate Quality Management.
- Medium Review Gate: At `MEDIUM` (5-9) on People or Legal-Compliance, documented safety engineering review is mandatory before D3/D5 sign-off.
- Zero Unverified Safety Clearance: Claiming 'No safety impact' without a documented safety assessment reference triggers `SAFETY_CLAIM_UNVERIFIED`.
<!-- UNIT_END:kb:sec_02 -->
## [UNIT:kb:sec_03] Risk Assessment Quantity Separation, Spreadsheet Integrity & CLI Operations (`53_risk_assessment_operational_rules.md`)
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
## [UNIT:kb:sec_04] 4-Level Automotive Complaint Escalation Matrix (Level 0-4) & Notification Protocol (`54_four_level_complaint_escalation_matrix.md`)
# 4-Level Automotive Complaint Escalation Matrix (Level 0-4) & Notification Protocol

## Step 1: Customer-Side Severity Evaluation (Severity 1-4)
`8d-initial-escalation-evaluation` (`escalation_evaluator.py`) computes `Severity = max(Customer Perception, Effect of Failure)` on a `1..4` scale:
- `Customer Perception` (`1..4`): `1` = Minor customer inquiry / standard statement requested; `2` = Noticeable dissatisfaction, formal 8D required, sorting internally/at customer, or Level-1 repeat defect at same customer; `3` = Severe customer dissatisfaction, formal escalation warning, or management attendance demanded; `4` = Formal customer escalation program opened.
- `Effect of Failure` (`1..4`): `1` = Sporadic functional/noise/corrosion deviation without field risk; `2` = Customer assembly disturbance, batch-related deviation (no field risk), or stock replacement at customer; `3` = Imminent customer line-stop or potential field exchange; `4` = Critical quality/safety incident, accident hazard, or contract-loss risk.

## Step 2 & Step 3: Internal Plant Quality A & B (1-3) and End-Rating Matrices (Level 0-4)
Manufacturing Plant Quality evaluates internal `A - Internal Occurrence` (`1` = Prevented by technical Poka-Yoke; `2` = Sporadic variation possible; `3` = Can recur anytime / high manual dependency) and `B - Internal Detection` (`1` = Guaranteed technical detection/Poka-Yoke; `2` = Moderate outgoing escape risk; `3` = No internal detection / high manual dependency):
- `A & B` Commutation Matrix (`B` rows `1..3` x `A` cols `1..3`): `B=1 -> [1, 1, 1]`, `B=2 -> [1, 2, 2]`, `B=3 -> [1, 2, 3]`.
- `End-Rating` Matrix (`A & B` rows `1..3` x `Severity` cols `1..4` -> `Escalation Level 0..4`): `A&B=1 -> [0, 1, 2, 3]`, `A&B=2 -> [1, 2, 3, 4]`, `A&B=3 -> [2, 2, 3, 4]`.
- Missing Internal A/B Guard: When `A` or `B` is not yet assessed at initial D0 intake, NEVER guess — return `PROVISIONAL_MISSING_INPUTS` with exact mathematical corridor `provisional_level_min..provisional_level_max`.

## Step 4: Functional Information Matrix (Level 0-4), PSCR Trigger & 9-Field Email Draft
- `Level 0`: Manufacturing Plant Quality | Internal tracking log | Local containment & closure.
- `Level 1`: 8D Cross-Functional Team & Plant Process/Customer Quality Engineer | Standard QMS workflow | D0-D8 action tracking.
- `Level 2`: Plant Quality Lead & Operations Management | Management review / plant escalation | Verified D3 stock balance, clean point & interim 8D.
- `Level 3`: Corporate Quality Management, Key Account / Commercial Interface & Business Unit Leadership | Immediate 9-field escalation email (attachments permitted) | Full 9-field executive summary.
- `Level 4`: Executive Leadership / COO, Business Unit Leadership & Corporate Quality Management | **Immediate 9-field escalation email — `SEND EMAIL WITHOUT ATTACHMENTS` (`attachments_allowed: False`)** | Executive alert + crisis briefing.
- `PSCR` Trigger & 9 Mandatory Email Fields (`Level >= 3`): Involve `Product Safety & Conformity Representative (PSCR)` + `automotive-risk-assessment-v3` whenever product safety/liability applies. Auto-draft 9 fields (`Customer & Plant`, `Part Name & Number`, `Complaint Description & Defect Pattern`, `Customer Impact / Line-Stop / Field Status`, `Suspect & Affected Quantities`, `Immediate Containment & Clean Point`, `Initial Root-Cause Hypothesis`, `Escalation Level & PSCR Flag`, `Next Milestone & Responsible Lead`) using `[MISSING INPUT]` for unknowns (`HUMAN_CONFIRMATION_REQUIRED`).
<!-- UNIT_END:kb:sec_04 -->

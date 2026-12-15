<!-- NAV_MAP_START -->
# VDA Volume 8D, IATF 16949 SI 20, AIAG CQI-20/CQI-18, VDA 6.3:2023 & Core Tools
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0` | **Source Docs:** `8`

| Unit ID | Topic | Lines | ~Tokens |
| --- | --- | --- | --- |
| `kb:sec_01` | IATF 16949:2016 (+ SI 20) & ISO 9001 Problem-Solving Requirements | `L17-L27` | ~384 |
| `kb:sec_02` | VDA Volume 8D Self-Assessment Criteria & 21 SQE Rejection Triggers | `L28-L61` | ~777 |
| `kb:sec_03` | VDA Standardized Complaint Process & VDA Volume 7 QDX Operational Summary | `L62-L75` | ~399 |
| `kb:sec_04` | VDA Field Failure Analysis & No-Trouble-Found (NTF) Governance | `L76-L90` | ~366 |
| `kb:sec_05` | VDA Lessons Learned & Horizontal Read-Across (Yokoten) Protocol | `L91-L103` | ~333 |
| `kb:sec_06` | AIAG CQI-20 Effective Problem Solving Operational Guide | `L104-L116` | ~330 |
| `kb:sec_07` | AIAG CQI-18 Error-Proofing Hierarchy, Red-Rabbit Testing & Bypass Controls | `L117-L130` | ~427 |
| `kb:sec_08` | VDA 6.3:2023 (P6/P7) Process Audit & Core Tools (2019-2026) | `L131-L146` | ~434 |
<!-- NAV_MAP_END -->

## [UNIT:kb:sec_01] IATF 16949:2016 (+ SI 20) & ISO 9001 Problem-Solving Requirements (`01_iatf_16949_and_iso_9001_problem_solving.md`)
# IATF 16949:2016 (+ SI 20) & ISO 9001 Problem-Solving Requirements

## Clause 10.2.3 Problem Solving & SI 20 Enforcement
IATF 16949 Clause 10.2.3 mandates a documented problem-solving process defining approach, containment, root cause analysis, systemic elimination, verification, and customer-prescribed format alignment. Under Sanctioned Interpretation 20 (SI 20), organizations must address all customer-reported complaints including field failures and NTF claims with traceable verification records.
Key operational check: every active 8D must connect physical containment (D3) to verified root cause (D4), error-proofed permanent actions (D5), quantitative validation (D6), and FMEA/Control Plan prevention updates (D7).

## Clause 10.2.4 Error-Proofing & Clause 8.7.1.5 Control of Reworked Product
- Clause 10.2.4 (Error-Proofing): Organizations must validate error-proofing devices for failure or simulated failure using master / Red-Rabbit challenge parts at defined frequencies documented in the Control Plan, maintaining calibration and bypass/override contingency controls.
- Clause 8.7.1.5 (Control of Reworked Product): Before performing rework during D3 containment or recovery, complete a formal risk analysis (FMEA impact) and obtain customer approval where required. Documented rework instructions, re-inspection verification, and traceability records are mandatory.
<!-- UNIT_END:kb:sec_01 -->
## [UNIT:kb:sec_02] VDA Volume 8D Self-Assessment Criteria & 21 SQE Rejection Triggers (`02_vda_volume_8d_and_self_assessment_criteria.md`)
# VDA Volume 8D Self-Assessment Criteria & 21 SQE Rejection Triggers

## Two-Stage Assessment Methodology Across 12 Columns
Every supplier 8D or internal draft is audited across 12 standardized columns: General, D1, D2, D3, D4 O (Occurrence), D4 N (Non-Detection), D5 O, D5 N, D6 O, D6 N, D7, D8:
1. Basic Requirements (OK / NOK, unweighted): Minimum audit threshold per column (complete header refs, cross-functional team, factual D2 with MSA/Is-Is-Not, implemented D3 with Clean Point, verified technical + systemic RCO and RCE, technical D5 actions for O and N, quantitative D6 proof for O and N, D7 PFMEA/Control Plan updates, D8 closure). HARD RULE: A single NOK column yields overall Basic Status = NOK regardless of high Excellence scores.
2. Excellence Rate (0 / 1 -> % per column and overall average %): Evaluates maturity beyond minimum compliance (concise summary, sustained D3 effectiveness monitoring, Clock 1 timeliness, independent moderation, horizontal read-across).

## SQE Rejection Triggers 1-10 (General Through D4)
The 8d-report-auditor-and-scorer skill screens reports against 21 OEM Supplier Quality Engineer (SQE) rejection triggers:
1. Missing or inconsistent header reference IDs/dates (General).
2. Missing champion or single-author team without cross-functional roles (D1).
3. Vague D2 symptom statement lacking part/lot scope or physical teardown facts.
4. Missing KT Is/Is-Not boundaries or missing VDA 5 MSA on boundary-sample disputes.
5. D3 containment phrased in future tense ('will be sorted') rather than completed.
6. Incomplete supply-chain stock balance or overcount/undercount mismatch in D3.
7. Missing verified Clean Point lot/serial marking on parts and containers.
8. Missing sorting/inspection effectiveness confirmation for D3 containment.
9. 'Human error / operator carelessness' cited as terminal D4 root cause.
10. Missing separation between Occurrence (D4 O) and Escape / Non-Detection (D4 N).

## SQE Rejection Triggers 11-21 (Systemic D4 Through Compliance)
11. Missing systemic root cause explaining how QMS allowed the defect mechanism.
12. Correlation presented as causation without physical/statistical verification (switch-on/off).
13. 6M Blindspot (>= 2 empty or LOW-evidence M-branches without documented exclusion).
14. D5 relying solely on operator retraining/awareness without CQI-18 error-proofing.
15. Missing detection improvement (D5 N) or missing Red-Rabbit challenge test plan.
16. Missing VDA 2 PPA / PPAP or side-effect risk review on D5 process/material changes.
17. Missing quantitative D6 validation ('zero customer complaints' is insufficient).
18. Closing D3 containment prior to verified quantitative D6 effectiveness proof.
19. Missing PFMEA (AP H/M/L), Control Plan 2024, or horizontal Read-Across updates in D7.
20. Silent omissions, unflagged assumptions, or derived numbers replacing [DATA MISSING].
21. Legally risky blame/liability wording or missing PSCR review on safety-relevant claims.
<!-- UNIT_END:kb:sec_02 -->
## [UNIT:kb:sec_03] VDA Standardized Complaint Process & VDA Volume 7 QDX Operational Summary (`03_vda_complaint_process_and_qdx_summary.md`)
# VDA Standardized Complaint Process & VDA Volume 7 QDX Operational Summary

## Standardized Triage & Communication Interfaces
The VDA Standardized Complaint Process harmonizes supplier-OEM exchanges through structured escalation gates and common milestones:
- Initial Evaluation Gate: Separate genuine product defects from logistics/administrative claims or No-Trouble-Found (NTF) returns using objective incoming inspection criteria.
- Structured Reporting Milestones: Align initial containment notice (typically 24h), verified containment status (within 3 working days), interim root-cause status (within 10 working days), and verified 8D closure.
- Standardized Status Codes: Mark unverified analytical hypotheses explicitly as interim/provisional rather than presenting tentative theories as final closure.

## VDA Volume 7 QDX Data Exchange & 1:n Defect Splitting
VDA Volume 7 (QDX - Quality Data Exchange) defines structured XML schemas for automated OEM-supplier portal interoperability:
- 1:n Split Rule: When a single customer notification contains distinct, physically independent failure modes (e.g., dimensional burr plus packaging contamination), split into separate tracked 8D sub-cases so each RCO/RCE chain stays clean and auditable.
- XML Export Readiness: case_kb_manager.py generates clean QDXCaseRecord XML manifests linking case IDs, triage containers, and SHA-256 evidence records without exposing raw internal logs.
<!-- UNIT_END:kb:sec_03 -->
## [UNIT:kb:sec_04] VDA Field Failure Analysis & No-Trouble-Found (NTF) Governance (`04_vda_field_failure_analysis_and_ntf.md`)
# VDA Field Failure Analysis & No-Trouble-Found (NTF) Governance

## Structured Field Return Triage & Non-Destructive Preservation
Field returns require non-destructive evidence preservation before disassembly or functional stress testing:
- Chain of Custody: Log serial/date codes, vehicle mileage/time-in-service, mounting orientation, and macro photos immediately upon receipt.
- Test Sequence Discipline: Execute non-destructive inspections (visual, X-ray/CT, resistance/leak checks) before destructive teardown or end-of-line bench cycling that might erase transient evidence (e.g., loose crimp, debris, intermittent seal).
- Conditional Boundary Testing: Standard EOL tests at ambient 23 C often miss field failures triggered by thermal extremes, vibration, voltage drop, or moisture ingress.

## No-Trouble-Found (NTF) Verification Rules
Never classify a field claim as NTF ('No Trouble Found') solely because a standard EOL bench test passes:
1. Confirm measurement system capability (VDA 5 MSA) and test-stand correlation against customer diagnostic fault codes.
2. Replicate field boundary conditions (temperature cycling, mechanical load, dynamic actuation, fluid exposure).
3. Document formal OEM-supplier NTF agreement triggers when repeated returns exhibit identical symptom patterns across multiple vehicles.
<!-- UNIT_END:kb:sec_04 -->
## [UNIT:kb:sec_05] VDA Lessons Learned & Horizontal Read-Across (Yokoten) Protocol (`05_vda_lessons_learned_and_read_across.md`)
# VDA Lessons Learned & Horizontal Read-Across (Yokoten) Protocol

## Embedding Lessons Learned Into Engineering Standards
Effective D7/D8 closure ensures verified 8D findings prevent future launches and sister processes from repeating the same mistake:
- Beyond Folder Archiving: Simply storing an 8D PDF does not satisfy D7 prevention. Actionable takeaways must flow directly into Design Guidelines, DFMEA/PFMEA baseline templates, Control Plan standards, and APQP/PPA phase-gate checklists.
- Structured Entry Format: Capture defect mode, verified technical/systemic RCO+RCE, proven Poka-Yoke countermeasure, applicability scope (process family/material/product class), and FMEA baseline reference.

## Horizontal Read-Across (Yokoten) Verification Checklist
1. Identify all sister lines, duplicate fixtures, shared tooling families, common sub-suppliers, and upcoming greenfield launches carrying the same failure mechanism.
2. Verify physical implementation status per sister site/line (`IMPLEMENTED` / `SCHEDULED` / `NOT_APPLICABLE` with technical justification) rather than generic statements.
3. Link horizontal read-across sign-off to D8 closure and management review tracking.
<!-- UNIT_END:kb:sec_05 -->
## [UNIT:kb:sec_06] AIAG CQI-20 Effective Problem Solving Operational Guide (`06_aiag_cqi_20_effective_problem_solving_guide.md`)
# AIAG CQI-20 Effective Problem Solving Operational Guide

## Fact-Driven Problem Isolation & Data Integrity
AIAG CQI-20 emphasizes structured team alignment, process-centric root cause verification, and disciplined tool progression:
- Observation at the Gemba: Inspect physical defect parts, witness the running operation, and compare good vs. suspect material streams directly on the shopfloor.
- Stratified Data Collection: Stratify defect rates by cavity, spindle, fixture, shift, raw material batch, and time window before launching multivariate statistical tools.
- Measurement First: Validate gauge repeatability and attribute agreement before interpreting process scatter.

## Switch-On / Switch-Off Causation Proof & Escape Thinking
- Causation vs. Correlation: A candidate factor identified in 6M/Is-Is-Not becomes a verified root cause ONLY when turning the factor ON produces the exact defect mode and turning it OFF eliminates it cleanly under controlled trials.
- Dual Escape Lens: Every manufacturing or supplier problem-solving cycle must examine why the downstream control failed (escape cause) alongside why the process created the defect (occurrence cause).
<!-- UNIT_END:kb:sec_06 -->
## [UNIT:kb:sec_07] AIAG CQI-18 Error-Proofing Hierarchy, Red-Rabbit Testing & Bypass Controls (`07_aiag_cqi_18_error_proofing_guide.md`)
# AIAG CQI-18 Error-Proofing Hierarchy, Red-Rabbit Testing & Bypass Controls

## 3-Level Poka-Yoke Selection Hierarchy (Prefer Upper Tiers)
When selecting permanent corrective actions in D5 (`8d-fmea-cp-ppf-advisor`), evaluate countermeasures from highest to lowest robustness:
- Level 1 — Elimination / Design Out: Redesign geometry, process sequence, or part symmetry so the error condition is physically impossible (e.g., asymmetric locating pin preventing 180-degree misassembly).
- Level 2 — Prevention / Stop-Before-Defect: Machine interlock, tooling stop, or fixture sensing that blocks cycle start whenever an input parameter, part presence, or orientation is out of spec.
- Level 3 — Automated Detection & Containment: 100% inline vision, force-displacement curve check, or eddy-current test that traps and auto-quarantines non-conforming parts in a locked chute without relying on manual judgement.

## Red-Rabbit Challenge Parts, Bypass Rules & Control Plan Coupling
- Red-Rabbit Validation: Every detection or prevention Poka-Yoke device requires serialized master OK and known-bad (Red-Rabbit) test pieces verified at shift start, after tooling/program changes, and post-maintenance.
- Bypass & Degradation Protocol: Define explicit lockdown controls if an error-proofing sensor faults (immediate line stop or authorized 100% backup containment + backward quarantine since last passed Red-Rabbit check).
- Control Plan 2024 Link: Document device ID, challenge frequency, master part IDs, and reaction plan directly in D7 Control Plan updates.
<!-- UNIT_END:kb:sec_07 -->
## [UNIT:kb:sec_08] VDA 6.3:2023 (P6/P7) Process Audit & Core Tools (2019-2026) (`08_vda_6_3_p6_p7_and_core_tools_2024_2026.md`)
# VDA 6.3:2023 (P6/P7) Process Audit & Core Tools (2019-2026)

## VDA 6.3:2023 P6/P7 Scoring & Asterisk (*) Downgrade Rules
The 8d-vda63-process-auditor skill scores Process Element P6 (Process Analysis/Production) and P7 (Customer Care/Satisfaction/Service) strictly on {0, 4, 6, 8, 10}:
- Base Grade: A (>= 90%), B (80% to < 90%), C (< 80%).
- Automatic Downgrade to B: Any (*) asterisk question scored 4, any non-(*) question scored 0, or any evaluated element score in [70%, 80%).
- Automatic Downgrade to C: Any (*) asterisk question scored 0, or any evaluated element score < 70%.
- Frame-Lock Protection: Always generate a 150-250 word steelman counter-argument and recommend an optional clean-chat cross-check on critical OEM reports or L3_RED cases.

## AIAG-VDA FMEA 2019 Action Priority, Control Plan 2024 & VDA 2 PPA 2026
- AIAG-VDA FMEA 2019: Use deterministic Action Priority (`H` / `M` / `L`) from `(S, O, D)` ranks in 1..10 via fmea_ap_engine.py — NEVER calculate obsolete RPN (`S x O x D`).
- AIAG Control Plan (1st Ed. 2024): D7 updates must document Poka-Yoke validation rows, Red-Rabbit frequency, Safe Launch containment (e.g., first 3 production lots post-PCA), Pass-Through Characteristics (PTC), and explicit reaction plans.
- VDA Volume 2 PPA (7th Ed. 2026) / AIAG PPAP: Any D5 material, design, tooling/cavity, process-parameter, or sub-supplier/site change triggers formal customer PPA/PPAP notification review (`PENDING_HUMAN_REVIEW`).
- SAFE Warnings (IEC 82079-1): Safety-critical shopfloor instructions follow Signal Word + Hazard Source + Consequence + Avoidance.
<!-- UNIT_END:kb:sec_08 -->

---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Volume 8D (2018) Self-Assessment"
  - "IATF 16949:2016 (10.2.3, 10.2.4)"
retrieval_tags:
  - vda-8d-2018
  - self-assessment
  - basic-requirements
  - excellence-rate
  - sqe-21-triggers
---

# VDA Volume 8D Self-Assessment Criteria & 21+ SQE Rejection Triggers

## Two-Stage Assessment Methodology Across 12 Columns
Every supplier 8D or internal draft is audited across 12 standardized columns: General, D1, D2, D3, D4 O (Occurrence), D4 N (Non-Detection), D5 O, D5 N, D6 O, D6 N, D7, D8:
1. Basic Requirements (OK / NOK, unweighted): Minimum audit threshold per column (complete header refs, cross-functional team, factual D2 with MSA/Is-Is-Not, past-tense D3 with physical Clean Point marking, confirmed technical + systemic RCO and RCE with Control Plan `cp_reference`, technical D5 actions for O and N, quantitative D6 proof with zero `PROPOSED`-only entries, D7 PFMEA revision + Control Plan + Read-Across, D8 closure). HARD RULE: A single NOK column yields overall Basic Status = NOK.
2. Excellence Rate (0 / 1 -> % per column and average %): Measures maturity beyond minimum compliance.

## Customer SQE Rejection Triggers 1-10 (General Through D4)
`8d-report-auditor-and-scorer` screens reports against 21+ Customer SQE rejection triggers:
1. Missing or inconsistent header reference IDs/dates (General).
2. Missing champion or single-author team without cross-functional roles (D1).
3. Vague D2 symptom statement lacking part/lot scope or physical teardown facts.
4. Missing KT Is/Is-Not boundaries or missing Gage R&R / MSA on measurement disputes.
5. D3 containment phrased in future tense ('will be sorted') rather than completed.
6. Incomplete supply-chain stock balance or overcount/undercount mismatch in D3.
7. Missing verified physical Clean Point marking on parts and containers.
8. Missing sorting/inspection effectiveness confirmation for D3 containment.
9. 'Human error / operator carelessness' cited as terminal D4 root cause.
10. Missing separation between Occurrence (D4 O) and Escape / Non-Detection (D4 N) or missing Escape Control Plan reference.

## Customer SQE Rejection Triggers 11-21 (Systemic D4 Through Compliance)
11. Missing systemic root cause explaining how the QMS allowed the defect mechanism.
12. Correlation presented as causation without physical/statistical verification (switch-on/off).
13. 6M Blindspot (>= 2 empty or LOW-evidence M-branches without documented exclusion).
14. D5 relying solely on operator retraining/awareness without CQI-18 error-proofing.
15. Missing detection improvement (D5 N) or missing Red-Rabbit challenge test plan.
16. Missing VDA 2 PPA / PPAP or side-effect risk review on D5 process/material changes.
17. Missing quantitative D6 validation or exporting `PROPOSED` ideas as completed D6.
18. Closing D3 containment prior to verified quantitative D6 effectiveness proof.
19. Missing PFMEA revision/AP update, Control Plan 2024 update, or horizontal Read-Across in D7.
20. Silent omissions, unflagged assumptions, or derived numbers replacing `[MISSING INPUT]`.
21. Legally risky blame/liability wording or missing PSCR review on safety-relevant claims.

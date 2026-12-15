---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "IATF 16949:2016+SI20"
  - "VDA Volume 4 (8D)"
  - "AIAG CQI-20"
  - "AIAG CQI-18"
retrieval_tags:
  - tool-catalog
  - d0-to-d8
  - msa
  - c0-sampling
  - poka-yoke
  - zero-llm-math
---

# D0-D8 Automotive Method Catalog & Quality Gate Criteria

## D0 to D3: Preparation, Team, Problem Definition & Containment
- D0 (Preparation): Perform Pre-8D triage, emergency response actions (ERA), and initial escalation evaluation (8d-initial-escalation-evaluation).
- D1 (Team): Assign cross-functional team (Champion, Production, Engineering, Quality, Maintenance/Logistics) — avoid single-person 8Ds.
- D2 (Problem Description): Build factual 5W2H and Kepner-Tregoe IS/IS-NOT (Distinctions & Changes). Verify measurement capability FIRST using MSA Type 1 (Cg/Cgk >= 1.33, Q_MS <= 15%) or VDA 5 Gage R&R (%GRR <= 10% capable, <= 30% conditional) and Cohen's Kappa (>= 0.75) for visual inspection. Check VDA NTF criteria on field returns.
- D3 (Containment): Account for 100% of suspect population N0 across Plant -> Warehouse -> In-Transit -> OEM Plant -> Consignment -> Field. Never use future tense ('will be sorted'); verify clean-point marking and rework risk (IATF 8.7.1.5).

## D4 to D5: Root Cause Separation & Error-Proofing Selection
- D4 (Root Cause Analysis): Rate all 6M categories (HIGH/MEDIUM/LOW evidence); >= 2 LOW/empty categories require a Gap Report. Maintain strict separation between Occurrence (RCO) and Escape / Non-Detection (RCE), drilling both down to Technical and Systemic causes. Validate every chain bottom-up ('Because Why N, therefore Why N-1') and prove correlation with physical switch-on/off trials.
- D5 (Permanent Corrective Actions): Enforce 1:1 mapping from verified RCO/RCE to technical actions. Apply CQI-18 Poka-Yoke hierarchy (Elimination > Prevention > Detection) and verify detection fixes with Red-Rabbit challenge parts. Check VDA Volume 2 PPA (2026) / AIAG PPAP notification triggers and run side-effect risk checks before cut-in.

## D6 to D8: Quantitative Validation, Systemic Prevention & Closure
- D6 (Implementation & Validation): Record exact serial/lot cut-in and validate effectiveness quantitatively using c=0 sampling plans (Binomial n=[59, 149, 299, 598] at 95% confidence for p=[5%, 2%, 1%, 0.5%] or Hypergeometric for finite lots), SPC capability (Cpk >= 1.33/1.67), and Fisher/Welch pre/post hypothesis tests. NEVER close D3 containment until D6 quantitative proof passes.
- D7 (Prevention): Update DFMEA/PFMEA using AIAG-VDA 2019 Action Priority (H/M/L - never RPN), update AIAG Control Plan 2024 (Poka-Yoke row, Red-Rabbit frequency, Safe Launch, PTC), and complete horizontal Read-Across (Yokoten) across sister lines/plants.
- D8 (Closure): Score complete report against VDA Volume 8D rubric, perform fresh-context VDA 6.3 review for critical OEM reports, archive Lessons Learned, and record human sign-off.

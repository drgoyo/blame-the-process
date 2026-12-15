---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Volume 8D (2018)"
  - "VDA Volume 7 QDX"
  - "IATF 16949:2016 (10.2.3)"
retrieval_tags:
  - pre-8d-triage
  - two-clocks-rule
  - resumption
  - l1-l4-escalation
  - qdx-split
---

# Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing

## Pre-8D Container Selection & 1:n Defect Splitting
Select the smallest effective problem-solving container before starting D0 so teams avoid administrative overload:
1. Rejection: Unjustified claim or NTF confirmed by specification and MSA verification.
2. 2D / Quick Fix or 4D / QRQC: Localized internal or minor single-point deviation contained immediately.
3. Quality History / QDXShortConfirmation / Short-8D: Recurring low-severity tracking or single-shipment logistics deviation.
4. Full-8D: Customer functional or line-disruption complaint requiring full RCO/RCE root cause analysis. Split multi-defect notifications into 1:n independent sub-cases per VDA Volume 7 QDX.
5. DMAIC / PSCR: Chronic process scatter triggers DMAIC; safety, regulatory, or homologation risk immediately triggers PSCR.

## Two-Clocks Rule & 30-Second Async Resumption
Never conflate customer portal deadlines with physical root-cause readiness:
- Clock 1 (Customer SLA Clock): Governs D3 containment and portal update windows (e.g., 24h initial containment, 3 WD verified stock balance, 10 WD systemic update).
- Clock 2 (Technical Evidence Clock): Governs teardown, metallography, MSA, and physical switch-on/off verification.
- Interim Rule: When Clock 1 expires before Clock 2 finishes, deliver D0-D3 in past tense plus D4 marked `[PROVISIONAL]` with leading working hypothesis, excluded `REJECTED_BY_DATA` paths, and dated test milestones.
- 30-Second Resumption: Upon session return or `Case_Backup_Handoff.md` upload, render a 5-line status card (`<= 150` words) covering discipline, Clock 1/2, coverage bar, delta `EV-xxx`, and next leverage action.

## Adaptive L1 to L4 Method Escalation
Start every case on L1 and escalate only when complexity triggers require deeper methods (max 1 primary recommendation + 1 slim alternative):
- L1 (Default): 5W2H, change-point check, ERA/D3 stock mass balance, Calculator PPM, separate 5-Why RCO/RCE.
- L2 (Standard 8D): Multi-lot or multi-shift ambiguity -> Kepner-Tregoe IS/IS-NOT, Pareto/defect map, 6M Ishikawa, CQI-18 Poka-Yoke.
- L3 (Statistical): Measurement dispute, skewed scatter, or multi-factor interaction -> Crossed ANOVA Gage R&R / VDA 5, 14-distribution Capability Sixpack (`standard_rule1`), Welch-t/MWU/Fisher/FDR, Shainin Red X.
- L4 (Crisis / Field / Safety): 4-module Risk Assessment v3.1 (5x5 + Wilson + PSCR), VDA Field Failure Analysis (NTF), FTA, Weibull, `c=0` sampling, DoE.

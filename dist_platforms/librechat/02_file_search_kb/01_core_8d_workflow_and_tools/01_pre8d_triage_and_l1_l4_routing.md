---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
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
1. Rejection: Unjustified claim or NTF confirmed by specification/MSA verification.
2. 2D / Quick Fix or 4D / QRQC: Localized internal or minor single-point deviation contained immediately.
3. Quality History / QDXShortConfirmation / Short-8D: Recurring low-severity administrative tracking or single-shipment logistics deviation.
4. Full-8D: Customer functional/line-disruption complaint or chronic defect requiring full RCO/RCE root cause analysis. Split multi-defect complaints into 1:n independent sub-cases per VDA Volume 7 QDX.
5. DMAIC / PSCR: Chronic process scatter (> 10% scrap/long-term Cpk gap) triggers DMAIC; safety/regulatory/homologation risk immediately triggers PSCR.

## Two-Clocks Rule & 30-Second Async Resumption
Never conflate OEM portal deadlines with physical root-cause readiness:
- Clock 1 (Customer SLA Clock): Governs D3 containment and initial submission windows (typically 24h alert, 3 WD containment, 10 WD systemic update).
- Clock 2 (Technical Evidence Clock): Governs teardown, metallography, MSA, and physical switch-on/off trials.
- Interim Rule: When Clock 1 expires before Clock 2 finishes, deliver D0-D3 final plus D4 marked [PROVISIONAL] with dated test milestones.
- 30-Second Resumption: Upon session return (> 24h pause or new file upload), summarize /mnt/data/case_briefing.md in <= 5 lines (discipline, both clocks, delta EV-xxx facts, open blockers, max 3 options).

## 3-Gate Adaptive Tool Escalation (L1 to L4)
Start every case on L1 and escalate only when complexity triggers require deeper methods (max 1 primary recommendation + 1 slim alternative):
- Gate 1 (L1 Default): 5W2H, G8D state fork ('Something Changed' vs. 'Never Been There'), ERA/D3 stock mass balance, Calculator PPM, separate 5-Why RCO/RCE.
- Gate 2 (L2 Standard 8D): Triggered by multi-lot/multi-shift ambiguity -> Kepner-Tregoe IS/IS-NOT, Pareto/defect map, 6M Ishikawa, CQI-18 Poka-Yoke.
- Gate 3 (L3 Statistical): Triggered by measurement dispute, scatter, or multiple factors -> MSA Type 1 / VDA 5, Cohen's Kappa, SPC + Shapiro-Wilk, Welch-t/MWU/Fisher/FDR, Shainin Red X.
- Gate 4 (L4 Crisis / Field / Safety): Risk Assessment v3.1 (5x5 + Wilson + PSCR), VDA Field Failure Analysis (NTF), FTA, Weibull, c=0 sampling, DoE / Causal ML.

---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "Automotive OEM Customer-Specific Requirements (CSR)"
  - "IATF 16949 SI 20"
  - "VDA PSCR"
retrieval_tags:
  - customer-csr
  - deadlines
  - escalation-triggers
  - clock-1
  - sqe-triggers
---

# Automotive Customer Portal Deadlines, Escalation Thresholds & Clock-1 Governance

## Representative Automotive Customer 8D Portal Timelines (Clock 1 SLA)
Verify contract-specific customer portal SLAs during D0 triage (representative industry benchmarks; mark unverified deadlines as provisional timeline plans):
- Strict European OEM Portal Profile (1-3-10-20 WD): 1 working day D0/D3 containment acknowledgment, 3 working days verified stock balance & initial 8D, 10 working days root cause/PCA plan, 20 working days D6/D7/D8 closure.
- North American OEM Portal Profile: 24 hours emergency containment notice, 15 calendar days verified root cause & corrective action plan, 30 days validation closure.
- Tier-1 Module / System Integrator Profile (1-5-20): 24h emergency containment, 5 working days D2-D4 interim update, 20 working days full closure.
- Zero-km vs. Field Portal Profile: Zero-km claims prioritize 24h line-stop containment & clean-point marking; field claims prioritize NTF conditional bench correlation & mileage/batch Weibull stratification.

## Clock-1 Interim Submission Rules & Escalation Coupling
- Clock-1 Compliance Without Fake Causes: When portal SLA (Clock 1) arrives before lab/switch-on-off proof (Clock 2), use `8d-customer-wording-and-audit-shield` (`build_clock1_interim_frame`) to submit D3 in past tense, leading D4 `[HYPOTHESIS]`, empirically excluded `REJECTED_BY_DATA` paths, and dated verification milestones.
- Escalation Coupling: Run `8d-initial-escalation-evaluation` (`Level 0..4`) on D0 intake and re-evaluate whenever defect scope, line-stop risk, or safety/PSCR indicators change.

---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "OEM Customer-Specific Requirements (CSR)"
  - "IATF 16949 SI 20"
  - "VDA PSCR"
retrieval_tags:
  - oem-csr
  - deadlines
  - escalation-triggers
  - clock-1
  - sqe-triggers
---

# OEM Customer-Specific Deadlines, Escalation Programs & Clock 1 Rules

## Representative OEM 8D Portal Timelines (Clock 1 SLA)
Verify exact contract-specific OEM portal SLAs during D0 triage (typical automotive benchmarks):
- European Volume OEM Pattern A (European OEM Quality Manual style): 1 working day D0/D3 containment acknowledgement, 3 working days verified containment & initial 8D, 10 working days root cause/PCA plan, 20 working days D6/D7/D8 closure.
- North American Major OEM Pattern: 24 hours containment notification, 15 calendar days verified root cause & corrective action plan, 30 days validation closure.
- Tier-1 Powertrain / Chassis OEM Pattern (1-5-20): 24h emergency containment, 5 working days D2-D4 interim update, 20 working days full closure.
- Japanese OEM Pattern (Delta-QPR style): Strict S/R/E (Safety/Regulatory/Engineering) escalation flagging and repeat-occurrence triggers.

## Escalation Triggers & Program Thresholds (L0 to L3)
The 8d-initial-escalation-evaluation skill maps Severity (SEV-1..4) x Scope (SCOPE-1..4) deterministically to L0_GREEN..L3_RED:
- L3_RED (< 2h SLA): Safety/homologation risk with field exposure or multi-OEM spillover (PSCR + Recall Management escalation).
- L2_ORANGE (< 4h SLA): Any safety/regulatory uncertainty, OEM line-stop risk, unallocated transit balance > 0, sorting scrap >= 5%, repeat defect (4 VDA criteria), or active OEM special escalation status.
- Precautionary Hold: Missing critical inputs (`safety_regulatory_risk`, `field_exposure`, `multi_oem_impact`, `clean_point`) block L0_GREEN deterministically.

---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "ISO 31000"
  - "VDA PSCR"
  - "AIAG-VDA FMEA"
retrieval_tags:
  - severity-scales
  - probability-scales
  - pscr
  - people-safety
  - legal-compliance
---

# Qualitative 5x5 Severity/Probability Scales & PSCR Escalation Triggers

## 5x5 Severity (1-5) & Probability (1-5) Scale Definitions
- Probability Scale (1-5): 1 = Rarely (isolated/exceptional event), 2 = Improbably (unlikely under normal process control), 3 = Possible (occasional recurrence plausible), 4 = Probably (frequent/expected without intervention), 5 = Certainly (systematic/certain occurrence).
- Severity Scale (1-5 across People, Product Function, Customer Production, Legal-Compliance): 1 = Negligible/Cosmetic, 2 = Minor nuisance or minor rework, 3 = Moderate functional degradation or customer sorting disruption, 4 = Major loss of function / customer line stop / reversible injury risk, 5 = Critical safety hazard / severe injury / regulatory non-compliance / field recall trigger.

## PSCR Escalation Rules & Mandatory Human Sign-Off
- High / Very-High People or Legal-Compliance Gate: Whenever `People` or `Legal-Compliance` reaches `HIGH` (10-15) or `VERY_HIGH` (16-25), trigger immediate Product Safety & Conformity Representative (PSCR) escalation involving Operations Management and Corporate Quality Management.
- Medium Review Gate: At `MEDIUM` (5-9) on People or Legal-Compliance, documented safety engineering review is mandatory before D3/D5 sign-off.
- Zero Unverified Safety Clearance: Claiming 'No safety impact' without a documented safety assessment reference triggers `SAFETY_CLAIM_UNVERIFIED`.

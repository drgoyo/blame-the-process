---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "AIAG CQI-18 Guide to Effective Error Proofing"
  - "IATF 16949 (10.2.4)"
retrieval_tags:
  - cqi-18
  - error-proofing
  - poka-yoke
  - red-rabbit
  - bypass-control
---

# AIAG CQI-18 Error-Proofing Hierarchy, Red-Rabbit Testing & Bypass Controls

## 3-Level Poka-Yoke Selection Hierarchy (Prefer Upper Tiers)
When selecting permanent corrective actions in D5 (`8d-fmea-cp-ppf-advisor`), evaluate countermeasures from highest to lowest robustness:
- Level 1 — Elimination / Design Out: Redesign geometry, process sequence, or part symmetry so the error condition is physically impossible (e.g., asymmetric locating pin preventing 180-degree misassembly).
- Level 2 — Prevention / Stop-Before-Defect: Machine interlock, tooling stop, or fixture sensing that blocks cycle start whenever an input parameter, part presence, or orientation is out of spec.
- Level 3 — Automated Detection & Containment: 100% inline vision, force-displacement curve check, or eddy-current test that traps and auto-quarantines non-conforming parts in a locked chute without relying on manual judgment.

## Red-Rabbit Challenge Parts, Bypass Rules & Control Plan Coupling
- Red-Rabbit Validation: Every detection or prevention Poka-Yoke device requires serialized master OK and known-bad (Red-Rabbit) test pieces verified at shift start, after tooling/program changes, and post-maintenance.
- Bypass & Degradation Protocol: Define explicit lockdown controls if an error-proofing sensor faults (immediate line stop or authorized 100% backup containment + backward quarantine since last passed Red-Rabbit check).
- Control Plan 2024 Link: Document device ID, challenge frequency, master part IDs, and reaction plan directly in D7 Control Plan updates.

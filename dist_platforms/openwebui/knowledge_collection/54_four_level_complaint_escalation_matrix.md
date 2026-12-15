---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "Automotive 4-Level Complaint Escalation Matrix"
  - "VDA PSCR"
  - "IATF 16949:2016 (10.2.3)"
retrieval_tags:
  - escalation-level-0-to-4
  - customer-perception
  - effect-of-failure
  - occurrence-detection-ab
  - escalation-email-draft
  - pscr
---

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

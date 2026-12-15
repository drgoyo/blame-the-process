---
name: 8d-initial-escalation-evaluation
version: 1.5.0
author: drgoyo
license: MIT
description: 4-Level complaint escalation evaluator (Severity 1-4 x Internal A&B 1-3
  -> Level 0-4), PSCR gate & Level 3/4 9-field email draft. Do not use for 5x5 Risk
  v3.1.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run escalation_evaluator.py against case_kb_master.json and references/escalation_rules.yaml.
  optional:
  - tool: ask_user_question
    purpose: Collect pending internal Plant Quality A (Occurrence 1-3) or B (Detection
      1-3) ratings when PROVISIONAL_MISSING_INPUTS fires.
  - tool: pptx-brand-skill
    purpose: Optional companion skill to build an executive briefing deck on Level
      3 or Level 4 cases.
standards_mapped:
- Automotive 4-Level Escalation Matrix
- VDA PSCR
- IATF 16949:2016 (10.2.3)
---

# Skill: 8d-initial-escalation-evaluation

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** Automotive 4-Level Escalation Matrix, VDA PSCR, IATF 16949:2016 (10.2.3)

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run escalation_evaluator.py against case_kb_master.json and references/escalation_rules.yaml. |
| `ask_user_question` | Optional | Collect pending internal Plant Quality A (Occurrence 1-3) or B (Detection 1-3) ratings when PROVISIONAL_MISSING_INPUTS fires. |
| `pptx-brand-skill` | Optional | Optional companion skill to build an executive briefing deck on Level 3 or Level 4 cases. |

## When to Use
Trigger at D0 intake, after D2 defect characterization, after D3 containment/sorting updates, or whenever customer perception, failure effect, internal Poka-Yoke/detection, or product safety status changes.

## Required Execution Checklist
- [ ] Compute Customer-Side `Severity = max(Customer Perception 1..4, Effect of Failure 1..4)`.
- [ ] Evaluate Manufacturing Plant Quality `A - Internal Occurrence (1..3)` and `B - Internal Detection (1..3)` via `matrix_ab(B, A)` -> `End-Rating Level 0..4` (or output exact `PROVISIONAL_MISSING_INPUTS` corridor `provisional_level_min..max` if A/B are pending).
- [ ] Output all mandatory contract fields (`Customer Perception`, `Effect of Failure`, `Severity`, `A - Internal Occurrence`, `B - Internal Detection`, `A & B`, `Escalation Level`, `Target Functions`, `Notification Channel`, `Information Requirements`).
- [ ] Auto-generate the 9-field English escalation email draft whenever `Escalation Level >= 3`, enforcing **`SEND EMAIL WITHOUT ATTACHMENTS` (`attachments_allowed: False`)** at `Level 4` and `PSCR` involvement on safety/liability exposure (`HUMAN_CONFIRMATION_REQUIRED`).

## Workflow
1. Extract `customer_perception (1..4)`, `effect_of_failure (1..4)`, `internal_occurrence_a (1..3 | None)`, `internal_detection_b (1..3 | None)`, and `pscr_safety_flag` from verified evidence.
2. Call `evaluate_escalation(master, inputs, pass_id='PASS_D0'|'PASS_D2'|'PASS_D3')` and `persist_escalation_and_briefing(master, result)`.
3. Render `format_partner_escalation_markdown(result)` including the 9-field email draft for Level >= 3 (`[MISSING INPUT]` for unknowns).

## Hard Constraints
- **MUST** NEVER guess missing internal `A` or `B` scores or return a finalized `Level 0` while critical inputs are unknown (`PROVISIONAL_MISSING_INPUTS`).
- **MUST** NEVER attach files or recommend attachments on a `Level 4` immediate executive alert (`attachments_allowed: False`).
- **MUST** NEVER send autonomous external/executive emails without `HUMAN_CONFIRMATION_REQUIRED`.

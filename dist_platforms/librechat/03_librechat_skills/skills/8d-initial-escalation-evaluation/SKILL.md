---
name: 8d-initial-escalation-evaluation
version: 1.2.0
author: David Oertel
license: MIT
description: D0/D2/D3 automotive escalation evaluator scoring Severity (SEV-1..4)
  x Scope (SCOPE-1..4) across L0_GREEN..L3_RED with safety overrides and Precautionary
  Hold on missing inputs.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run escalation_evaluator.py against case_kb_master.json and escalation_rules.yaml.
  optional:
  - tool: ask_user_question
    purpose: Collect missing safety, field, multi-OEM, or clean-point answers when
      PRECAUTIONARY_HOLD fires.
  - tool: pptx-brand-skill
    purpose: Optional companion skill to build an executive briefing deck on L2_ORANGE
      or L3_RED tiers.
standards_mapped:
- AIAG-VDA FMEA (S=8/9/10)
- VDA PSCR
- OEM CSR Escalation Tiers
---

# Skill: 8d-initial-escalation-evaluation

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** AIAG-VDA FMEA (S=8/9/10), VDA PSCR, OEM CSR Escalation Tiers

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run escalation_evaluator.py against case_kb_master.json and escalation_rules.yaml. |
| `ask_user_question` | Optional | Collect missing safety, field, multi-OEM, or clean-point answers when PRECAUTIONARY_HOLD fires. |
| `pptx-brand-skill` | Optional | Optional companion skill to build an executive briefing deck on L2_ORANGE or L3_RED tiers. |

## When to Use
Trigger at D0 intake, after D2 characterization, after D3 containment balance updates, or whenever safety, field exposure, or line-stop risk changes.

## Required Execution Checklist
- [ ] Provide explicit values or None for critical fields (`safety_regulatory_risk`, `field_exposure`, `multi_oem_impact`, `clean_point`).
- [ ] Confirm `L0_GREEN` is blocked via `PRECAUTIONARY_HOLD` whenever critical inputs are missing.
- [ ] Persist `escalation_history` and `current_escalation` into `/mnt/data/case_kb_master.json`.
- [ ] Present notification drafts marked `HUMAN_CONFIRMATION_REQUIRED` with transparent EV-xxx rationale.

## Workflow
1. Assemble D0/D2/D3 input dictionary from `/mnt/data/case_kb_master.json`.
2. Call `evaluate_escalation(master, inputs, pass_id='PASS_D0'|'PASS_D2'|'PASS_D3')`.
3. Call `persist_escalation_and_briefing(master, result)` so `/mnt/data/case_briefing.md` shows the active escalation tier.
4. If `precautionary_hold` is True, ask at most 2-3 bundled clarification questions.

## Hard Constraints
- **MUST** NEVER return L0_GREEN while safety, field, multi-OEM, or clean-point status is unknown.
- **MUST** NEVER trigger autonomous external customer or management notifications without `HUMAN_CONFIRMATION_REQUIRED`.

---
name: 8d-fmea-cp-ppf-advisor
version: 1.5.0
author: drgoyo
license: MIT
description: AIAG-VDA 2019 FMEA Action Priority (H/M/L, never RPN), Control Plan 2024
  readiness (Poka-Yoke, Red-Rabbit) & VDA 2 PPA triggers. Do not use for SPC or Gage
  R&R.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run fmea_ap_engine.py deterministically for AP lookup, CP 2024 readiness,
      and PPA triggers.
  optional:
  - tool: file_search
    purpose: Consult flat KB docs 27_aiag_cqi_18_error_proofing_reference.md and 28_vda_6_3_2023_and_core_tools_2024_2026_reference.md.
standards_mapped:
- AIAG-VDA FMEA (2019)
- AIAG Control Plan (1st Ed. 2024)
- VDA Volume 2 PPA (7th Ed. 2026)
- IEC 82079-1 SAFE
---

# Skill: 8d-fmea-cp-ppf-advisor

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** AIAG-VDA FMEA (2019), AIAG Control Plan (1st Ed. 2024), VDA Volume 2 PPA (7th Ed. 2026), IEC 82079-1 SAFE

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run fmea_ap_engine.py deterministically for AP lookup, CP 2024 readiness, and PPA triggers. |
| `file_search` | Optional | Consult flat KB docs 27_aiag_cqi_18_error_proofing_reference.md and 28_vda_6_3_2023_and_core_tools_2024_2026_reference.md. |

## When to Use
Trigger during D3 rework risk assessment, D4 FMEA reverse-check, D5 Poka-Yoke/PPA planning, and D7 PFMEA + Control Plan 2024 closure.

## Required Execution Checklist
- [ ] Compute Action Priority (`H`/`M`/`L`) via `calculate_action_priority(s, o, d)` — NEVER compute legacy RPN.
- [ ] Verify Control Plan 2024 rows include Poka-Yoke verification, Red-Rabbit frequency, Safe Launch, and reaction plan.
- [ ] Check VDA Volume 2 PPA / AIAG PPAP triggers via `check_vda2_ppa_triggers()` for any D5 change.
- [ ] Mark PPA/PPAP notification decisions `PENDING_HUMAN_REVIEW`.

## Workflow
1. Evaluate pre- and post-PCA (S, O, D) rankings with `calculate_action_priority()`.
2. Run `check_control_plan_2024_readiness()` on proposed D7 Control Plan updates.
3. Run `check_vda2_ppa_triggers()` on proposed D5 process/material/tooling modifications.

## Hard Constraints
- **MUST** NEVER compute, cite, or rank risks using obsolete RPN (`S x O x D`).
- **MUST** NEVER substitute retraining alone for CQI-18 Poka-Yoke controls when AP = H.

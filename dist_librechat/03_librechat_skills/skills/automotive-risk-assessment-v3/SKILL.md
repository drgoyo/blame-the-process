---
name: automotive-risk-assessment-v3
version: 1.2.0
author: David Oertel
license: MIT
description: 4-module Automotive Risk Assessment v3.1 (5x5 matrix without N0 lock,
  FMEA_ORDINAL_ONLY guard, disjoint containment balance, 95% Wilson cap, PSCR gate)
  exported to clean .xlsx.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Execute risk_excel_generator_v3_1.py / run_risk_agent.py and verify_xlsx().
  optional:
  - tool: ask_user_question
    purpose: Clarify whether People / Legal-Compliance exposure triggers PSCR escalation
      review.
standards_mapped:
- ISO 31000
- VDA PSCR
- AIAG-VDA FMEA 2019
---

# Skill: automotive-risk-assessment-v3

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** ISO 31000, VDA PSCR, AIAG-VDA FMEA 2019

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Execute risk_excel_generator_v3_1.py / run_risk_agent.py and verify_xlsx(). |
| `ask_user_question` | Optional | Clarify whether People / Legal-Compliance exposure triggers PSCR escalation review. |

## When to Use
Trigger during D0/D3/D5 when formal qualitative 5x5 risk scoring, probability chain projection, containment balance verification, Wilson detection capping, or PSCR escalation gating is needed.

## Required Execution Checklist
- [ ] Keep Modules 1 (5x5) & 2 (Probability) active even when `quantity=None` and `n0=None`.
- [ ] Strictly separate `case.quantity`, `chain.reference_quantity`, and `case.n0` (`null` stays `null`, never default to `0`).
- [ ] Reject `FMEA_ORDINAL_ONLY` inside Module 2 probability chains and reject `accounted > n0` in Module 3.
- [ ] Verify `verify_xlsx() == PACKAGE_CHECK_PASSED` and preserve `PENDING_HUMAN_REVIEW` / `NOT_PERFORMED` on Module 4.

## Workflow
1. Build schema v2.0 JSON payload citing verified `source_ids`.
2. Run `run_risk_agent.py --input payload.json --output-dir /mnt/data/` (or `evaluate_and_export()`).
3. If repairing/re-exporting an existing workbook, use `--reexport-xlsx <in.xlsx> --reexport-output <out.xlsx>`.

## Hard Constraints
- **MUST** NEVER multiply ordinal FMEA S/O/D scores (1-10) as probabilities.
- **MUST** NEVER issue automated release (`NOT_PERFORMED`) or recall (`NOT_PERFORMED`) decisions.
- **MUST** escalate to PSCR review (`YES`) whenever `People` or `Legal-Compliance` reaches `HIGH` or `VERY_HIGH`.

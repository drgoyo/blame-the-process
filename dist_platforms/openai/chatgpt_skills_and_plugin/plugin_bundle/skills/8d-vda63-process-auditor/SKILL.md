---
name: 8d-vda63-process-auditor
version: 1.2.0
author: David Oertel
license: MIT
description: VDA 6.3:2023 P6 & P7 process auditor scoring {0,4,6,8,10} with automatic
  (*) asterisk and <70%/<80% downgrade rules plus a 150-250 word Frame-Lock steelman
  counter-argument.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run vda63_scorer.py deterministically on P6/P7 question evaluations.
  optional:
  - tool: artifacts
    purpose: Display P6/P7 audit scorecard and Frame-Lock challenge brief.
standards_mapped:
- VDA 6.3:2023 (P6/P7)
- IATF 16949:2016
- VDA Volume 20 AIQM
---

# Skill: 8d-vda63-process-auditor

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA 6.3:2023 (P6/P7), IATF 16949:2016, VDA Volume 20 AIQM

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run vda63_scorer.py deterministically on P6/P7 question evaluations. |
| `artifacts` | Optional | Display P6/P7 audit scorecard and Frame-Lock challenge brief. |

## When to Use
Trigger before closing critical OEM 8D reports (Pre-D3/D5/D8), on repeat defects, on L3_RED cases, or when conducting VDA 6.3 P6/P7 process verification.

## Required Execution Checklist
- [ ] Accept only `{0, 4, 6, 8, 10}` question scores (`None` for non-applicable).
- [ ] Enforce automatic downgrade to `B` on any `(*)` score=4, non-`(*)` score=0, or element `[70%, 80%)`.
- [ ] Enforce automatic downgrade to `C` on any `(*)` score=0 or element `< 70%`.
- [ ] Generate 150-250 word Frame-Lock steelman challenge before final OEM submission.

## Workflow
1. Evaluate relevant P6 (Manufacturing) and P7 (Customer Care) audit questions with objective evidence.
2. Invoke `score_vda63_audit(questions)` and review any `downgrade_reasons`.
3. Invoke `generate_frame_lock_counter_argument()` and advise an independent fresh-chat audit review on critical claims.

## Hard Constraints
- **MUST** NEVER override automatic VDA 6.3 (*) or element-threshold downgrades.
- **MUST** keep formal audit grading decisions strictly under human authority (`PENDING_HUMAN_REVIEW`).

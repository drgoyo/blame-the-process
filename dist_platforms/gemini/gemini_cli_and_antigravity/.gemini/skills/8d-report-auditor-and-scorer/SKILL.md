---
name: 8d-report-auditor-and-scorer
version: 1.2.0
author: David Oertel
license: MIT
description: Supplier & internal 8D report auditor scoring all 12 VDA Volume 8D columns
  (Basic OK/NOK where 1 NOK = overall NOK + Excellence %) and screening 21 OEM SQE
  rejection triggers.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run audit_8d_report.py against references/vda_8d_assessment_rubric.json.
  optional:
  - tool: artifacts
    purpose: Render clean 12-column audit scorecard Markdown artifact.
  - tool: docx-brand-skill
    purpose: Optional companion skill for formal supplier 8D evaluation or rejection
      documents.
standards_mapped:
- VDA Volume 8D (2018)
- IATF 16949 SI 20
- Automotive SQE Rejection Criteria
---

# Skill: 8d-report-auditor-and-scorer

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Volume 8D (2018), IATF 16949 SI 20, Automotive SQE Rejection Criteria

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run audit_8d_report.py against references/vda_8d_assessment_rubric.json. |
| `artifacts` | Optional | Render clean 12-column audit scorecard Markdown artifact. |
| `docx-brand-skill` | Optional | Optional companion skill for formal supplier 8D evaluation or rejection documents. |

## When to Use
Trigger when reviewing an incoming supplier 8D report for acceptance/rejection OR before submitting an authored 8D report to an OEM portal.

## Required Execution Checklist
- [ ] Score all 12 VDA 8D columns (`General`, `D1`..`D8`) for Basic (`OK`/`NOK`) and Excellence (`0-100%`).
- [ ] Enforce unweighted rule: any single `NOK` column forces `overall_basic = 'NOK'`.
- [ ] Surface all triggered SQE rejection points (e.g., future tense D3, human-error D4, retraining-only D5).
- [ ] Flag critical OEM submissions for fresh-context VDA 6.3 / Frame-Lock cross-check.

## Workflow
1. Parse supplier or active case payload into structured discipline dictionary.
2. Run `score_8d_report(report)` using `vda_8d_assessment_rubric.json`.
3. If `overall_basic == 'NOK'`, output evidence gaps and constructive `supplier_rejection_draft` for human review.

## Hard Constraints
- **MUST** NEVER pass an 8D report as Overall Basic `OK` if any single discipline column is `NOK`.
- **MUST** maintain legally neutral, evidence-based tone without accusing individuals.

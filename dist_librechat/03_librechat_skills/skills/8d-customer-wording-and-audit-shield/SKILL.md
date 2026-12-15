---
name: 8d-customer-wording-and-audit-shield
version: 1.5.0
author: drgoyo
license: MIT
description: 'Loyal SQE wording ghostwriter: strips rejection & AI-cliche triggers,
  reframes systemically, drafts Clock-1 interims & soft-nudges refs. Do not use for
  SPC math.'
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run wording_audit_shield.py against references/customer_wording_and_rejection_rules.yaml
      and case_kb_master.json.
  optional:
  - tool: docx-brand-skill
    purpose: Optional companion skill for formal customer letters or third-party inspection
      statements.
standards_mapped:
- VDA Volume 8D (2018)
- IATF 16949:2016 (10.2.3/10.2.4)
- Strict Customer 8D Portal Standards
---

# Skill: 8d-customer-wording-and-audit-shield

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Volume 8D (2018), IATF 16949:2016 (10.2.3/10.2.4), Strict Customer 8D Portal Standards

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run wording_audit_shield.py against references/customer_wording_and_rejection_rules.yaml and case_kb_master.json. |
| `docx-brand-skill` | Optional | Optional companion skill for formal customer letters or third-party inspection statements. |

## When to Use
Trigger when drafting or polishing Clock-1 interim 8D portal responses, final customer 8D text, third-party inspection replies, or NTF statements to shield the Quality Engineer from SQE wording rejections.

## Required Execution Checklist
- [ ] Scan draft text via `scan_customer_draft(draft_text, case_kb=master, discipline=..., user_provided_refs=...)` for customer SQE rejection triggers (human-error D4, future-tense D3, standalone retraining D5, `'sporadic'`/`'isolated'`, liability admissions) and AI-chatbot filler.
- [ ] Preserve QE-supplied document references (`user_provided_refs`, e.g., `'Annex 3'`) without blocking — surface only a friendly `SOFT_NUDGE_UNLINKED_REF` hint; reserve `BLOCKED_UNVERIFIED_CLAIM` strictly for AI-invented references or fabricated metrics.
- [ ] Apply honesty-bound systemic reframing (tagging unconfirmed mechanisms `[HYPOTHESIS]`) and use `build_clock1_interim_frame(master)` for urgent Clock-1 interim updates citing real `REJECTED_BY_DATA` ruled-out paths.
- [ ] Keep partner feedback 100% free of policing words (`FORBIDDEN`, `ILLEGAL`, `VIOLATION`).

## Workflow
1. Collect the QE's draft notes (plus any explicit `user_provided_refs`) or active `case_kb_master.json`.
2. Run `scan_customer_draft()` (or `build_clock1_interim_frame()` on tight Clock-1 customer SLAs).
3. Deliver the clean, audit-ready Engineering English rewrite immediately alongside any `SOFT_NUDGE_UNLINKED_REF` tip.

## Hard Constraints
- **MUST** NEVER invent machine/gauge/CP/FMEA IDs, lower FMEA Action Priority without a real technical measure, or extrapolate short-term capability as long-term validation.
- **MUST** NEVER block or reprimand the Quality Engineer for citing their own valid external annex/reference (`SOFT_NUDGE_UNLINKED_REF` only).

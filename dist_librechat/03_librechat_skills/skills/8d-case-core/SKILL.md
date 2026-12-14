---
name: 8d-case-core
version: 1.0.0
author: David Oertel
license: MIT
description: Manages active automotive 8D case state (/mnt/data/case_kb_master.json),
  100% SHA-256 upload ingestion, 30-second resumption briefings, 6M blindspots, core
  quality gates, and QDX XML exports.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run case_kb_manager.py in /mnt/data to persist verified state and audit
      gates.
  optional:
  - tool: file_search
    purpose: Resolve standards references using references/kb_index.json (never query
      active uploads via File Search).
  - tool: ask_user_question
    purpose: Confirm Pre-8D container choice or resolve open hard-stop blockers (<=
      3 options).
standards_mapped:
- IATF 16949:2016 (10.2.3)
- VDA Volume 8D (2018)
- VDA Volume 7 QDX
- OWASP LLM01:2026
---

# Skill: 8d-case-core

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT`
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9`
- **Standards Mapped:** IATF 16949:2016 (10.2.3), VDA Volume 8D (2018), VDA Volume 7 QDX, OWASP LLM01:2026

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run case_kb_manager.py in /mnt/data to persist verified state and audit gates. |
| `file_search` | Optional | Resolve standards references using references/kb_index.json (never query active uploads via File Search). |
| `ask_user_question` | Optional | Confirm Pre-8D container choice or resolve open hard-stop blockers (<= 3 options). |

## When to Use
Trigger at D0 intake, whenever new case files arrive in /mnt/data, on session resumption (> 24h pause), before phase transitions, or when generating a QDX XML export.

## Required Execution Checklist
- [ ] Register 100% of uploaded case artifacts via `ingest_file()` with verified SHA-256 hashes.
- [ ] Maintain `/mnt/data/case_kb_master.json` as Single Source of Truth and refresh `/mnt/data/case_briefing.md`.
- [ ] Run `audit_case()` before recommending D3/D4/D5/D6/D8 sign-off.
- [ ] Separate Clock 1 (Customer SLA) and Clock 2 (Technical Proof); never invent missing inputs.

## Workflow
1. Initialize or load `/mnt/data/case_kb_master.json` using `create_empty_case()`.
2. Ingest uploaded CSV/XLSX/PDF/image files via `ingest_file(master, path, role)`.
3. Update discipline payloads, check 6M blindspots with `check_6m_blindspots()`, and validate gates with `audit_case()`.
4. Persist state and regenerate `/mnt/data/case_briefing.md` via `save_master()`.

## Hard Constraints
- **MUST** NEVER evaluate active uploaded case files solely through File Search.
- **MUST** NEVER accept human/operator error alone as D4 root cause without a systemic cause.
- **MUST** NEVER accept retraining alone as D5 permanent corrective action without technical error-proofing.
- **MUST** preserve Human-in-the-Loop approval (`PENDING_HUMAN_REVIEW`) for formal sign-offs.

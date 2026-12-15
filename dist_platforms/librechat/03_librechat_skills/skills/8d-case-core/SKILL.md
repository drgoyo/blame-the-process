---
name: 8d-case-core
version: 1.5.0
author: drgoyo
license: MIT
description: 8D case state, 100% TOC/file/turn intake, 3-step context gate, backup
  handoff & rehydration in /mnt/data. Do not use for SPC/MSA math or customer wording
  scans.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run case_kb_manager.py, intake_toc_and_context.py, slice_reader.py, and
      verify_fidelity.py in /mnt/data.
  optional:
  - tool: file_search
    purpose: Resolve flat 24-file KB references via references/kb_index.json (never
      query active uploads via File Search).
  - tool: ask_user_question
    purpose: Run the 3-Step Context Understanding Gate or confirm Pre-8D triage (<=
      3 options; free-text allowed).
  - tool: subagent:spec-research-subagent
    purpose: 'Optional read-only 9-field text handoff (share_files: false, attachments_forwarded:
      False) for technical specs.'
standards_mapped:
- IATF 16949:2016 (10.2.3)
- VDA Volume 8D (2018)
- VDA Volume 7 QDX
- OWASP LLM01:2026
---

# Skill: 8d-case-core

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** IATF 16949:2016 (10.2.3), VDA Volume 8D (2018), VDA Volume 7 QDX, OWASP LLM01:2026

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run case_kb_manager.py, intake_toc_and_context.py, slice_reader.py, and verify_fidelity.py in /mnt/data. |
| `file_search` | Optional | Resolve flat 24-file KB references via references/kb_index.json (never query active uploads via File Search). |
| `ask_user_question` | Optional | Run the 3-Step Context Understanding Gate or confirm Pre-8D triage (<= 3 options; free-text allowed). |
| `subagent:spec-research-subagent` | Optional | Optional read-only 9-field text handoff (share_files: false, attachments_forwarded: False) for technical specs. |

## When to Use
Trigger at D0 intake, on every new upload (including Case_Backup_Handoff.md or prior .xlsx rehydration), on substantive user chat turns, after > 24h pauses, before discipline gates, or when exporting QDX XML.

## Required Execution Checklist
- [ ] Step 1 (Intake, Rehydration & TOC Sync): If a `*_Case_Backup_Handoff_*.md` or prior 8D `.xlsx` is uploaded, run `rehydrate_case_from_backup_or_xlsx()`. Otherwise parse 100% of uploads via `ingest_file(..., intake_dir='/mnt/data/intake')` and verify `verify_fidelity.py` (`numeric_invariants_ok` & `nav_pointers_ok`).
- [ ] Step 2 (Two-Pass Slicing & User-Input Ledger): Slice multi-page/multi-sheet sources via `slice_reader.py --mark-consumed` (`scan_coverage == 1.0`), tag `register_evidence(..., claim_type=...)`, track D4 `CONFIRMED_BY_TEST` / `REJECTED_BY_DATA` (`register_d4_cause`) and D3-D7 action statuses (`register_action_item`), and log turns via `log_user_input()`.
- [ ] Step 3 (3-Step Context Understanding Gate): Build `build_context_understanding_gate()` (3-line mirror: `Understood`, `Applicable Technical Specs`, `Open Gaps / Contradictions`) + `ask_user_question` (`<= 3` options, free-text & 'Not yet decidable' allowed; non-blocking on urgent 24h D3). Sanitize any optional `prepare_spec_research_request()` handoff (`attachments_forwarded: False`).
- [ ] Step 4 (Briefing & Companion Backup Handoff): Refresh `/mnt/data/case_briefing.md` via `save_master()` and emit `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` via `export_case_backup_handoff()` alongside milestones or on user request.

## Workflow
1. Initialize/load `/mnt/data/cases/<case_id>/case_kb_master.json` (or `/mnt/data/case_kb_master.json`) or rehydrate seamlessly via `rehydrate_case_from_backup_or_xlsx()`.
2. Ingest uploaded files non-destructively via `ingest_file()` + `verify_fidelity.py`, consume all `required_unit_ids` via `slice_reader.py --mark-consumed`, and seal via `mark_source_complete()`.
3. Present the 3-line Context Mirror (`build_context_understanding_gate()`) paired with `ask_user_question` (or numbered plain-text fallback when unavailable).
4. Maintain `register_d4_cause()` (`REVIEW | VERIFIED | CONFIRMED_BY_TEST | REJECTED_BY_DATA`) and `register_action_item()` (`PROPOSED` blocked from D6 via `project_d6_implemented_actions()`), validate `audit_case()`, and export `Case_Backup_Handoff.md`.

## Hard Constraints
- **MUST** NEVER overwrite original uploads, forward binary/image attachments to `spec-research-subagent`, or mark sources `PROCESSED_100PCT` when `scan_coverage < 1.0`.
- **MUST** NEVER project `PROPOSED` actions into D6 implemented effectiveness or mark `CONFIRMED_BY_TEST` without resolvable `test_evidence_refs`.
- **MUST** NEVER write internal backup JSON markers into customer `.xlsx` sheets — keep backups strictly in separate `<case_id>_Case_Backup_Handoff_v<seq>_<sha8>.md` files.
- **MUST** preserve Human-in-the-Loop approval (`PENDING_HUMAN_REVIEW`) for formal sign-offs.

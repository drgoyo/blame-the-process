---
name: 8d-case-core
version: 1.2.0
author: David Oertel
license: MIT
description: 8D case state, 100% TOC/file/user-input intake & quality gates in /mnt/data/case_kb_master.json;
  Two-Pass Nav-Maps, numeric fidelity, 30s briefings, 6M blindspots, and QDX XML.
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
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** IATF 16949:2016 (10.2.3), VDA Volume 8D (2018), VDA Volume 7 QDX, OWASP LLM01:2026

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run case_kb_manager.py, intake_toc_and_context.py, slice_reader.py, and verify_fidelity.py in /mnt/data. |
| `file_search` | Optional | Resolve standards references using references/kb_index.json (never query active uploads via File Search). |
| `ask_user_question` | Optional | Confirm Pre-8D container choice or resolve open hard-stop blockers (<= 3 options). |

## When to Use
Trigger at D0 intake, on every new upload in /mnt/data, on every substantive user chat turn (user_inputs_ledger), on session resumption (> 24h pause), before phase transitions, or when generating a QDX XML export.

## Required Execution Checklist
- [ ] Step 1 (Intake & Topological TOC Sync): Register 100% of uploaded artifacts via `ingest_file(..., intake_dir='/mnt/data/intake')` or `intake_toc_and_context.py` to emit `<src_id>_inventory.json` and `<src_id>_clean.md` (plus `<src_id>_nav.md` sidecar on >150 pages or >1.8 MiB) without altering originals.
- [ ] Step 2 (Mathematical Fidelity Proof): Run `verify_fidelity.py` on every `<src_id>_inventory.json` to verify 100% numeric & sign multiset invariance (`numeric_invariants_ok`) and exact `Lstart-Lend` Nav-Map pointers (`nav_pointers_ok`).
- [ ] Step 3 (Two-Pass Slicing & 100% Set Reconciliation): Inspect `slice_reader.py --nav-only`, systematically read every unit/sheet/ghost page with `--mark-consumed` (`scan_coverage == 1.0`), resolve `<50`-alnum `ocr_required_pages` or `PENDING_VISION` items, and lock via deterministic `mark_source_complete()`.
- [ ] Step 4 (User-Input Ledger & Quality Gates): Archive every substantive user turn via `log_user_input()` (`INP-xxx`), resolve to `CONSUMED_100PCT` via `mark_user_input_consumed()` with verified `EV-xxx`, run `audit_case()`, and refresh `/mnt/data/case_briefing.md` via `save_master()`.

## Workflow
1. Initialize or load `/mnt/data/case_kb_master.json` using `create_empty_case()`.
2. Run `ingest_file(master, path, role, intake_dir='/mnt/data/intake')` (or `intake_toc_and_context.py`) followed immediately by `verify_fidelity.py --inventory /mnt/data/intake/<src_id>_inventory.json`.
3. For multi-page (>15 pages) or multi-sheet files, run `slice_reader.py --nav-only` and consume all `required_unit_ids` (`--pages`, `--section`, `--sheet`, `--lines` with `--mark-consumed`), resolve any `OCR_OR_VISION_REQUIRED` / `PENDING_VISION` flags via `resolve_ocr_or_vision()`, and verify completion via `mark_source_complete()`.
4. Log every substantive user turn with `log_user_input()`, bind extracted facts to `EV-xxx` via `mark_user_input_consumed()`, validate `audit_case()` (`0` open `CRITICAL` hard stops), and persist `/mnt/data/case_briefing.md` (with the 100% Context Coverage bar) via `save_master()`.

## Hard Constraints
- **MUST** NEVER overwrite original uploaded files or mark a source `PROCESSED_100PCT` when `scan_coverage < 1.0`, `numeric_invariants_ok == False`, or `ghost_pages` / `ocr_required_pages` / `PENDING_VISION` remain unresolved.
- **MUST** NEVER evaluate active uploaded case files solely through File Search or leave `user_inputs_ledger` entries in `PENDING` status before sign-off.
- **MUST** NEVER accept human/operator error alone as D4 root cause or retraining alone as D5 permanent corrective action.
- **MUST** preserve Human-in-the-Loop approval (`PENDING_HUMAN_REVIEW`) for formal sign-offs.

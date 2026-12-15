# Blame the Process — Build, Verification & Multi-Platform Walkthrough (`v1.5.0`)

- **Author:** `drgoyo` | **License:** `MIT`
- **Prompt / Release Version:** `Prompt v3.5.0` / `Release v1.5.0`
- **Target Platforms:** LibreChat (`>= v0.8.8` / `v0.8.9+`), Google Gemini Skills/CLI/Antigravity, OpenAI Plugins/Projects/Codex, Anthropic Claude Skills/Projects/Code, Open WebUI (`>= v0.12.0`)

## 1. What Was Built in `v1.5.0`
1. **Flat, Single-Folder Clean-Room `File Search` KB (`24` Markdown Guides + Index, `0` Subfolders):** Built via `scripts_factory/02_build_english_kb.py` and verified (`24/24 PASS`, `0` subfolders, max section `1,496 <= 1,800` chars) for one-shot multi-select upload across LibreChat and Open WebUI.
2. **11 Modular `agentskills.io` Skills (`+ 1` All-in-One Fallback + `1` Multi-Platform Orchestrator) & `22` Deterministic Python Scripts:**
   - Added **Skill #11 (`8d-customer-wording-and-audit-shield`)** (`wording_audit_shield.py` + `customer_wording_and_rejection_rules.yaml`) with SQE trigger & AI-cliche stripping, honesty-bound Systemic Reframing, Clock-1 interim framing (`REJECTED_BY_DATA`), and `SOFT_NUDGE_UNLINKED_REF` (zero false-positive blocks on QE-supplied references).
   - Upgraded **`8d-stats-and-msa`** to Minitab-equivalent 14-distribution MLE ID (with 3P degenerate boundary guard -> automatic 2P/Johnson fallback), 6-panel Capability Sixpack (`ddof=1`, anti-alert-fatigue default `alarm_profile='standard_rule1'` + calm `diagnostic_hints[]`), 2026 SPC `.G/.Z/Cwk` dual view, and Crossed 2-Way ANOVA Gage R&R (`alpha=0.25` pooling, `xbar_pct_outside_limits >= 50%` anti-trap, `< 800 KiB` PNGs).
   - Upgraded **`8d-initial-escalation-evaluation`** to the generic 4-Level Complaint Escalation Matrix (`Severity = max(Perception 1..4, Effect 1..4)` x Plant `A&B 1..3` -> `Level 0..4`), `PROVISIONAL_MISSING_INPUTS` corridor, PSCR trigger, and automatic 9-field English email draft at `Level >= 3` (**`SEND EMAIL WITHOUT ATTACHMENTS`** at `Level 4`).
   - Upgraded **`8d-case-core`**, **`8d-rca-ishikawa-5why`**, **`8d-report-auditor-and-scorer`**, and **`8d-vda-aiag-excel-suite`** with 3-Step Context Understanding Gate (`ask_user_question`), `claim_type` separation, `FB = Y/N/?` (`Y` strictly on `CONFIRMED_BY_TEST`), verbal shopfloor trial bridge, 15-min D4 co-creation tests, `< 800 KiB` local Matplotlib Fishbone PNG fallback, `D6_PROPOSED_ACTION_LOCK`, `> 900`-char Sheet-2 unabridged overflow, pure customer `.xlsx` (`customer_excel_pure == True`), and separate `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` + lossless/emergency `.xlsx` rehydration.
3. **Cache-Optimized System Prompt `v3.5.0` & Sanitized Subagent Contract:** `2,795` `o200k_base` runtime body tokens (`<= 2,800`), static CAPC prefix, all 4 Top-30% primacy pillars, 7 XML boundaries, 2 contrast anchors, and single optional read-only `spec-research-subagent` (`share_files: false`, `attachments_forwarded: false`).

## 2. Verification Summary
- **`tests/test_public_sanitization_and_english_only.py` + `scripts_factory/99_public_release_gate.py`:** Verified **`0` violations** (`0` company/department leaks, `0` OEM/vendor brands, `0` personal names, `0` German words or umlauts, `0` extra runtime dependencies) across all repo files, `.xlsx` templates/exports, and all 6 multi-platform release ZIPs.
- **`3x uv run pytest`:** 100% deterministic pass across all 3 consecutive runs.

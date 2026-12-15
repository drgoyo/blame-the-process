# Blame the Process — Independent Quality, UX & Zero-Leak Evaluation Report (`v1.5.0`)

- **Author:** `drgoyo` | **License:** `MIT`
- **Prompt / Release Version:** `Prompt v3.5.0` / `Release v1.5.0`
- **Target Scope:** `dist_librechat/`, `dist_platforms/{librechat,gemini,openai,claude,openwebui}`, `releases/*.zip`, `README.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `scripts_factory/`

---

## Executive Summary

- **Architecture & Prompt Verification (`Prompt v3.5.0`):** `2,795` `o200k_base` runtime body tokens (`<= 2,800` ceiling), static CAPC prefix (`0` dynamic tokens), all 4 Top-30% primacy pillars verified, 7 XML boundaries, 2 anti-tone-bleed contrast anchors, 0 Format Tax, and all 6 Partner-not-Police UX invariants active.
- **Public Zero-Leak & 100% English Firewall:** Verified **`0`** company/platform internal leaks, **`0`** internal department codes, **`0`** concrete OEM/vendor brand or OEM house-norm names, **`0`** personal names, and **`0`** German words or umlauts across 100% of text files, `.xlsx` XML/cells/workbook properties, and nested `.zip` archives.

---

## Verified v1.5.0 Capability Matrix

| # | Domain | Status | Verified Implementation Evidence |
|---:|---|---|---|
| 1 | Zero-LLM-Math & Minitab-Equivalent SPC/MSA | **PASS** | `spc_minitab_engine.py` (14-dist MLE, 3P degenerate boundary guard, Box-Cox/Johnson, `ddof=1`, `alarm_profile='standard_rule1'`), `capability_sixpack_plot.py` (`< 800 KiB`), `msa_anova.py` (Crossed 2-Way ANOVA, `alpha=0.25` pooling, Xbar `>= 50%` outside anti-trap), `spc_msa_interpreter.py` (2026 `.G/.Z/Cwk`) |
| 2 | 4-Level Complaint Escalation Matrix (`Level 0-4`) | **PASS** | `escalation_evaluator.py` (`Severity = max(Perception 1..4, Effect 1..4)` x Plant `A&B 1..3` -> `Level 0..4`), `PROVISIONAL_MISSING_INPUTS` corridor, PSCR gate, 9-field email draft at `Level >= 3`, `SEND EMAIL WITHOUT ATTACHMENTS` at `Level 4` |
| 3 | Customer SQE Wording & Audit Shield (Skill #11) | **PASS** | `wording_audit_shield.py` strips SQE rejection & AI-cliche triggers, applies honesty-bound Systemic Reframing, builds Clock-1 interims with `REJECTED_BY_DATA`, and preserves QE references via `SOFT_NUDGE_UNLINKED_REF` (zero policing tone) |
| 4 | Causal Proof, Fishbone `Y/N/?` & Verbal Partner Bridge | **PASS** | `case_kb_manager.py` & `rca_validator.py` enforce `OBSERVATION | SOURCE_STATEMENT | HYPOTHESIS`, `FB = Y` strictly on `CONFIRMED_BY_TEST` (`test_evidence_refs`), `build_verbal_test_partner_bridge()`, 15-min D4 co-creation tests, and local `< 800 KiB` Matplotlib Fishbone PNG fallback |
| 5 | Pure 2-Sheet English `.xlsx` & Companion Handoff | **PASS** | `export_8d_suite.py` enforces dynamic anchor checks, `D6_PROPOSED_ACTION_LOCK`, `> 900`-char Sheet-2 unabridged overflow, `customer_excel_pure == True`, `PACKAGE_CHECK_PASSED`, and separate `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` + lossless/emergency `.xlsx` rehydration |
| 6 | Flat 24-Doc `File Search` KB (`0` Subfolders) | **PASS** | `02_file_search_kb/` (`24` numbered `.md` guides + `00_kb_navigation_index.json`, `0` subfolders, `24/24 PASS`, max section `1,496 <= 1,800` chars) |
| 7 | 3-Step Context Gate & Subagent Isolation | **PASS** | `build_context_understanding_gate()` + `ask_user_question` (`<= 3` options, free-text & `'Not yet decidable'` preserved); `prepare_spec_research_request()` enforces `share_files: false` & `attachments_forwarded: False` |
| 8 | 5-Platform `agentskills.io` Portability | **PASS** | `06_build_multiplatform_releases.py` compiles LibreChat, Gemini, OpenAI, Claude & Open WebUI targets (`11` specialist + `1` orchestrator skills, all descriptions `<= 165 <= 200` chars with `"Do not use for..."`) |

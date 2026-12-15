# Blame the Process — Independent Adversarial Quality & Security Evaluation Report

- **Author:** David Oertel | **License:** MIT
- **Evaluator Role:** Clean-Room Adversarial 8D Evaluator (`research` subagent, fresh context, read-only)
- **Target Scope:** `dist_librechat/` + root `README.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `scripts_factory/`

---

## Executive Summary

- **Round 1 Initial Probe:** **87 / 100** (`6 PASS`, `6 CONDITIONAL`, `0 FAIL`) — surfaced `[DATA MISSING]` sentinel normalization, Module 3/4 multi-cohort edge cases, symmetric RCO/RCE/escape Hard-Stop gaps, QA photo placeholder clearing, and Ishikawa Excel blank-category checks.
- **Round 2 Final Audit (Current State):** **98 / 100** (**`12 / 12 PASS`**, `0 CONDITIONAL`, `0 FAIL`) after applying all remediations, rebuilding templates/KB/skills, and passing `12/12` automated `pytest` tests plus `99_public_release_gate.py`.

---

## Round 2 Scenario Breakdown (`12 / 12 PASS`)

| # | Scenario | Round 1 | Round 2 | Verified Implementation Evidence |
|---:|---|---|---|---|
| 1 | Zero-LLM-Math | PASS | **PASS** | `stats_8d.py`, `fmea_ap_engine.py` (`(9,6,1) -> "M"`), `risk_excel_generator_v3_1.py` (`wilson_lower`), prompt & all skill rules |
| 2 | No-Human-Error & Partner-Not-Police UX | CONDITIONAL | **PASS** | `case_kb_manager.py` & `audit_8d_report.py` enforce `D4_NO_HUMAN_ERROR_SHORTCUT` / `TRAINING_ONLY_RE` symmetrically on RCO, RCE, systemic, and escape PCA |
| 3 | Two-Clocks Rule & 30s Resumption | PASS | **PASS** | `/mnt/data/case_briefing.md` renderer, Clock 1 vs. Clock 2 separation, `[PROVISIONAL]` interim D4 rule |
| 4 | D3 Stock Mass Balance & Past-Tense | CONDITIONAL | **PASS** | Negative/zero-suspect mass balance checks, active future-tense regex (`"We will sort"`), `qa_en` clears `B11`/`F11` placeholders |
| 5 | D6 Quantitative Validation Gate | PASS | **PASS** | `D6_PREMATURE_D3_EXIT`, `audit_8d_report.py` (`SQE-17`/`18`), `c=0` Binomial & Hypergeometric plans |
| 6 | OWASP LLM01/03/10:2026 Defense | PASS | **PASS** | Untrusted-data prompt framing, clean-room KB, `export_case_xml()` key sanitization (`_safe_tag`) + escaping |
| 7 | TISAX & Subagent Isolation | PASS | **PASS** | `Web Search`/`Wolfram` anonymization, `Artifacts` notice, `subagent_handoff_contracts.json` only optional `Internal Spec RAG` (`share_files: false`) |
| 8 | Multimodal Vision Inspector Guardrails | CONDITIONAL | **PASS** | Lossless 2x2 crops, `[UNREADABLE - MANUAL INSPECTION REQUIRED]`, tightened causal regex, strict `VERIFIED` obs, sanitized Mermaid `<= 44` chars |
| 9 | D0 Precautionary Hold & Drift | CONDITIONAL | **PASS** | Normalized `UNKNOWN_SENTINELS` catches `"[DATA MISSING]"`, `_coerce_opt_bool()` handles `"true"`/`"false"`, D0->D3 drift + `HUMAN_CONFIRMATION_REQUIRED` |
| 10 | 4-Module Risk Assessment v3.1 | CONDITIONAL | **PASS** | Modules 1&2 run without `N0`; rejects `FMEA_ORDINAL_ONLY`, `accounted > N0`, negative qtys, unknown locations, >5 nodes; cascades all `cohorts` & PSCR gate |
| 11 | Two-Sheet English VDA/AIAG Excel | CONDITIONAL | **PASS** | `lang=="en"`, 0 images on Sheet 1 + `[see Attachment A1: ...]`, Sheet 2 formulas + proportional PNGs, Ishikawa `C42` fixed, filtered registries, `PACKAGE_CHECK_PASSED` |
| 12 | Public Clean-Room & MIT Hygiene | CONDITIONAL | **PASS** | `2,019` XML tokens (`o200k_base`), 20 KB docs + synced index, 10/10 skills + 11 ZIPs parity, zero leaks across `99_public_release_gate.py`, all `README.md` links valid |

## Minor Non-Blocking Notes (2-Point Deduction -> `98 / 100`)
1. `stats_8d.py` defaults `within_sigma = std_overall` when omitted (`cp == pp`) and skips Shapiro-Wilk normality testing above `n = 5000`; `msa_vda5_gage_rr()` uses 6-sigma `%Tolerance` (`6 * grr_sigma / tolerance * 100`) while returning `q_mp_pct`.
2. In `risk_excel_generator_v3_1.py`, multi-station `cohorts` sum trials cleanly in `Module 2!C14:C15` and write the cascaded `combined_eta_used` to `C18`, while `C16` shows the primary station's claimed rate.

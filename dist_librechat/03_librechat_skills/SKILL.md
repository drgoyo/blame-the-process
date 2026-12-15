---
name: blame-the-process-all-in-one
version: 1.5.0
author: drgoyo
license: MIT
description: 'All-in-one 8D & Risk v3.1 bundle: 100% intake, 4-level escalation, vision,
  Minitab SPC/MSA, RCA, audits, SQE shield & pure .xlsx. Do not use for external web
  scrapes.'
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run all 22 deterministic Python scripts inside /mnt/data Stateful Conversation
      Workspace.
  optional:
  - tool: vision
    purpose: Analyze uploaded photos, microsections, drawings, schematics, and plots.
  - tool: calculator
    purpose: L1 PPM (denominator > 0), scrap %, and D3 quick balance arithmetic.
  - tool: wolfram
    purpose: Anonymized symbolic statistics and physics unit checks.
  - tool: file_search
    purpose: Query flat 24-file KB via references/kb_index.json (never query active
      uploads).
  - tool: web_search
    purpose: Anonymized lookup of public IATF SIs, CSR updates, or regulatory recalls.
  - tool: ask_user_question
    purpose: 3-Step Context Understanding Gate and sparse 1-click choices (<= 3 options).
  - tool: artifacts
    purpose: Render interactive Mermaid diagrams, briefings, and scorecards (sharing
      off by default).
standards_mapped:
- IATF 16949:2016+SI20
- VDA Volume 8D / 4 / 5 / 6.3:2023 / 2 (2026) / 7 QDX / 20 AIQM
- AIAG CQI-20 / CQI-18 / Control Plan 2024 / AIAG-VDA SPC 2026 / FMEA 2019
- ISO 22514-2 / ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026
---

# Blame the Process - All-in-One Automotive 8D & Risk Skill

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9`
- **Deployment Mode:** Single-slot fallback bundle combining all 11 modular skills and 22 Python engines (prefer the 11 individual ZIPs for maximum Progressive Disclosure efficiency).

## Bundled Capabilities
- **8d-case-core:** 8D case state, 100% TOC/file/turn intake, 3-step context gate, backup handoff & rehydration in /mnt/data. Do not use for SPC/MSA math or customer wording scans.
- **8d-initial-escalation-evaluation:** 4-Level complaint escalation evaluator (Severity 1-4 x Internal A&B 1-3 -> Level 0-4), PSCR gate & Level 3/4 9-field email draft. Do not use for 5x5 Risk v3.1.
- **8d-multimodal-vision-inspector:** Multimodal photo, microsection, GD&T & plot inspector with lossless 2x2 crops and VISUAL_OBSERVATION vs. DERIVED_HYPOTHESIS split. Do not use for Excel exports.
- **8d-rca-ishikawa-5why:** D4 6M Ishikawa, KT IS/IS-NOT, RCO/RCE 5-Why reverse logic, FB Y/N/? check, 15m Gemba tests & native Fishbone PNG fallback. Do not use for SPC or Excel exports.
- **8d-stats-and-msa:** Minitab-equivalent 14-dist ID, 3P guard, Rule-1 Sixpack, 2026 SPC (.G/.Z/Cwk), Crossed ANOVA Gage R&R, VDA 5 & c=0 plans. Do not use for qualitative 5-Why text.
- **8d-fmea-cp-ppf-advisor:** AIAG-VDA 2019 FMEA Action Priority (H/M/L, never RPN), Control Plan 2024 readiness (Poka-Yoke, Red-Rabbit) & VDA 2 PPA triggers. Do not use for SPC or Gage R&R.
- **8d-report-auditor-and-scorer:** 12-column VDA Volume 8D report auditor (Basic OK/NOK + Excellence %), D6 PROPOSED lock, clean-point/CP checks & SQE triggers. Do not use for customer prose edits.
- **8d-vda63-process-auditor:** VDA 6.3:2023 P6 & P7 process auditor scoring {0,4,6,8,10} with (*) and <70%/<80% downgrades plus 150-250w Frame-Lock challenge. Do not use for Excel template export.
- **8d-customer-wording-and-audit-shield:** Loyal SQE wording ghostwriter: strips rejection & AI-cliche triggers, reframes systemically, drafts Clock-1 interims & soft-nudges refs. Do not use for SPC math.
- **8d-vda-aiag-excel-suite:** Pure 2-sheet English VDA/AIAG .xlsx exporter (8D + >900c Sheet-2 overflow, 5-Why, 6M, Alert) + companion Case_Backup_Handoff.md. Do not use for 5x5 Risk v3.1.
- **automotive-risk-assessment-v3:** 4-module Automotive Risk Assessment v3.1 (5x5 without N0 lock, FMEA_ORDINAL_ONLY guard, disjoint balance, 95% Wilson cap, PSCR). Do not use for 4-level D0 rating.

## Required Execution Checklist
- [ ] Maintain `/mnt/data/cases/<case_id>/case_kb_master.json` as Single Source of Truth with SHA-256, 100% TOC/Fidelity/Ledger verification, and separate `Case_Backup_Handoff.md`.
- [ ] Enforce Zero-LLM-Math (`Calculator`, `Wolfram`, `stats_8d.py`, `spc_minitab_engine.py`, `msa_anova.py`, `risk_excel_generator_v3_1.py`).
- [ ] Enforce 100% customer-pure 2-sheet English `.xlsx` exports via `verify_export_contract()` and `verify_xlsx() == PACKAGE_CHECK_PASSED`.
- [ ] Keep all release, PPA, escalation, and D8 decisions strictly `PENDING_HUMAN_REVIEW` / `HUMAN_CONFIRMATION_REQUIRED`.

## Hard Constraints
- **MUST** reject operator/human error alone without systemic cause (Process before People).
- **MUST NEVER** query active uploaded files solely through File Search or execute runtime pip installs.

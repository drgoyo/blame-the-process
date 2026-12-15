---
name: blame-the-process-all-in-one
version: 1.2.0
author: David Oertel
license: MIT
description: All-in-one automotive 8D & Risk Assessment v3.1 skill bundling 100% TOC/file
  intake, vision, statistics, FMEA/8D/VDA 6.3 audits, and verified VDA/AIAG .xlsx
  exports in /mnt/data.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run all 17 deterministic Python scripts inside /mnt/data Stateful Conversation
      Workspace.
  optional:
  - tool: vision
    purpose: Analyze uploaded photos, microsections, drawings, schematics, and plots.
  - tool: calculator
    purpose: L1 PPM, scrap %, and D3 quick balance arithmetic.
  - tool: wolfram
    purpose: Anonymized symbolic statistics and physics unit checks.
  - tool: file_search
    purpose: Query 20-file KB via references/kb_index.json (never query active uploads).
  - tool: web_search
    purpose: Anonymized lookup of public IATF SIs, CSR updates, or recalls.
  - tool: ask_user_question
    purpose: Sparse 1-click Choice Architecture (<= 3 options).
  - tool: artifacts
    purpose: Render interactive Mermaid diagrams, briefings, and scorecards.
standards_mapped:
- IATF 16949:2016+SI20
- VDA Volume 8D / 4 / 5 / 6.3:2023 / 2 (2026) / 7 QDX / 20 AIQM
- AIAG CQI-20 / CQI-18 / Control Plan 2024 / AIAG-VDA FMEA 2019
- ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026
---

# Blame the Process - All-in-One Automotive 8D & Risk Skill

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9`
- **Deployment Mode:** Single-slot fallback bundle combining all 10 modular skills (prefer the 10 individual ZIPs for maximum Progressive Disclosure efficiency).

## Bundled Capabilities
- **8d-case-core:** 8D case state, 100% TOC/file/user-input intake & quality gates in /mnt/data/case_kb_master.json; Two-Pass Nav-Maps, numeric fidelity, 30s briefings, 6M blindspots, and QDX XML.
- **8d-initial-escalation-evaluation:** D0/D2/D3 automotive escalation evaluator scoring Severity (SEV-1..4) x Scope (SCOPE-1..4) across L0_GREEN..L3_RED with safety overrides and Precautionary Hold on missing inputs.
- **8d-multimodal-vision-inspector:** Multimodal defect photo, microsection, GD&T drawing & plot inspector with lossless 2x2 crops, unreadable flags, and strict VISUAL_OBSERVATION vs. DERIVED_HYPOTHESIS separation.
- **8d-rca-ishikawa-5why:** D4 root cause validator for 6M Ishikawa governance, Kepner-Tregoe IS/IS-NOT distinctions, separate RCO/RCE 3-Legged 5-Why reverse-logic checks, and Slate Mermaid RCA/FTA diagrams.
- **8d-stats-and-msa:** Zero-LLM-Math automotive statistics: MSA Type 1 (Cg/Cgk), VDA 5 Gage R&R, Cohen's Kappa, SPC (Cp/Cpk) + Shapiro-Wilk, Welch/MWU/Fisher/FDR, and c=0 Binomial/Hypergeometric plans.
- **8d-fmea-cp-ppf-advisor:** AIAG-VDA 2019 FMEA Action Priority (H/M/L, never RPN), AIAG Control Plan 2024 readiness (Poka-Yoke, Red-Rabbit, Safe Launch, PTC), and VDA Volume 2 PPA / PPAP trigger checks.
- **8d-report-auditor-and-scorer:** Supplier & internal 8D report auditor scoring all 12 VDA Volume 8D columns (Basic OK/NOK where 1 NOK = overall NOK + Excellence %) and screening 21 OEM SQE rejection triggers.
- **8d-vda63-process-auditor:** VDA 6.3:2023 P6 & P7 process auditor scoring {0,4,6,8,10} with automatic (*) asterisk and <70%/<80% downgrade rules plus a 150-250 word Frame-Lock steelman counter-argument.
- **8d-vda-aiag-excel-suite:** English VDA/AIAG .xlsx report generator (2-sheet 8D Report + Attachments with proportional PNGs, 3-Legged 5-Why, 6M Ishikawa, Quality Alert) verified via OOXML verify_xlsx().
- **automotive-risk-assessment-v3:** 4-module Automotive Risk Assessment v3.1 (5x5 matrix without N0 lock, FMEA_ORDINAL_ONLY guard, disjoint containment balance, 95% Wilson cap, PSCR gate) exported to clean .xlsx.

## Required Execution Checklist
- [ ] Maintain `/mnt/data/case_kb_master.json` as Single Source of Truth with SHA-256 & 100% TOC/Fidelity/Ledger verification.
- [ ] Enforce Zero-LLM-Math (`Calculator`, `Wolfram`, `stats_8d.py`, `risk_excel_generator_v3_1.py`).
- [ ] Enforce 100% English `.xlsx` exports via `verify_xlsx() == PACKAGE_CHECK_PASSED`.
- [ ] Keep all release, PPA, escalation, and D8 decisions strictly `PENDING_HUMAN_REVIEW`.

## Hard Constraints
- **MUST** reject operator/human error alone without systemic cause (Process before People).
- **MUST NEVER** query active uploaded files solely through File Search or execute runtime pip installs.

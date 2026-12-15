---
name: blame-the-process-all-in-one
version: 1.1.0
author: David Oertel
license: MIT
description: Combined all-in-one LibreChat skill bundling all 10 modular automotive
  8D, 100% TOC/file/user-input capture, vision, statistics, VDA/AIAG FMEA/8D/6.3 audit,
  Excel export, and Risk Assessment v3.1 engines for single-slot LibreChat deployments.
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
- **Author:** `David Oertel` | **License:** `MIT`
- **LibreChat Compatibility:** Minimum `v0.8.8` | Recommended `v0.8.9`
- **Deployment Mode:** Single-slot fallback bundle combining all 10 modular skills (prefer the 10 individual ZIPs for maximum Progressive Disclosure efficiency).

## Bundled Capabilities
- **8d-case-core:** Manages active automotive 8D case state (/mnt/data/case_kb_master.json), mathematically verified 100% TOC/file/user-input context capture, Two-Pass Navigation Maps, 30-second resumption briefings, 6M blindspots, core quality gates, and QDX XML exports.
- **8d-initial-escalation-evaluation:** Evaluates D0, D2, and D3 automotive escalation severity (SEV-1..4) and scope (SCOPE-1..4) using escalation_rules.yaml, hard safety/line-stop overrides, and Precautionary Hold against premature L0_GREEN.
- **8d-multimodal-vision-inspector:** Inspects damage photos, microsections, GD&T drawings, schematic flows, and plots with lossless quadrant crops and strict separation between VERIFIED VISUAL_OBSERVATION and linked DERIVED_HYPOTHESIS.
- **8d-rca-ishikawa-5why:** Validates 6M Ishikawa evidence governance, Kepner-Tregoe IS/IS-NOT distinctions, separate RCO/RCE 3-Legged 5-Why reverse-logic chains, and Automotive Engineering Slate Mermaid RCA/FTA diagrams.
- **8d-stats-and-msa:** Executes deterministic automotive quality statistics (MSA Type 1, VDA 5 Gage R&R, Cohen's Kappa, SPC + Shapiro-Wilk, Welch-t/MWU/Levene, Fisher Exact, Benjamini-Hochberg FDR, c=0 Binomial & Hypergeometric sampling).
- **8d-fmea-cp-ppf-advisor:** Computes AIAG-VDA 2019 FMEA Action Priority (H/M/L - never RPN), checks AIAG Control Plan 2024 completeness (Poka-Yoke, Red-Rabbit, Safe Launch, PTC), and screens VDA Volume 2 PPA / PPAP triggers.
- **8d-report-auditor-and-scorer:** Audits internal drafts or incoming supplier 8D reports deterministically across 12 VDA Volume 8D columns (Basic OK/NOK + Excellence %) and 21 SQE rejection triggers.
- **8d-vda63-process-auditor:** Scores VDA 6.3:2023 Process Elements P6 and P7 on {0,4,6,8,10} with official (*) asterisk and <70%/<80% automatic downgrade rules plus a 150-250 word Frame-Lock steelman counter-argument.
- **8d-vda-aiag-excel-suite:** Generates verified English VDA/AIAG standard .xlsx deliverables (2-sheet 8D Report + Attachments with proportional images, 3-Legged 5-Why, 6M Ishikawa Matrix, Quality Alert) validated by verify_xlsx().
- **automotive-risk-assessment-v3:** Executes 4-module Automotive Risk Assessment v3.1 (5x5 Matrix without quantity lock, FMEA_ORDINAL_ONLY probability chains, disjoint containment mass balance, 95% Wilson lower bound, PSCR gate) into verified Excel.

## Required Execution Checklist
- [ ] Maintain `/mnt/data/case_kb_master.json` as Single Source of Truth with SHA-256 registration.
- [ ] Enforce Zero-LLM-Math (`Calculator`, `Wolfram`, `stats_8d.py`, `risk_excel_generator_v3_1.py`).
- [ ] Enforce 100% English `.xlsx` exports via `verify_xlsx() == PACKAGE_CHECK_PASSED`.
- [ ] Keep all release, PPA, escalation, and D8 decisions strictly `PENDING_HUMAN_REVIEW`.

## Hard Constraints
- **MUST** reject operator/human error alone without systemic cause (Process before People).
- **MUST NEVER** query active uploaded files solely through File Search or execute runtime pip installs.

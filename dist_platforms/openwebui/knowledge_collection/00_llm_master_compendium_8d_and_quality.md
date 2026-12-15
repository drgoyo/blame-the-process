---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "IATF 16949:2016 (10.2.3, 10.2.4, 8.7.1.5, SI 20) / ISO 9001:2026"
  - "VDA Volume 8D (2018) / VDA Volume 4 / VDA Volume 7 QDX / VDA 6.3:2023"
  - "VDA Volume 2 PPA (2026) / VDA Volume 20 AIQM / AIAG-VDA FMEA (2019)"
  - "AIAG Control Plan (2024) / AIAG-VDA SPC (2026) / ISO 22514-2 / CQI-20 / CQI-18"
  - "ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026"
retrieval_tags:
  - master-compendium
  - tier-1-operative
  - context-understanding-gate
  - four-level-escalation
  - two-clocks-rule
  - eleven-skills
  - customer-wording-shield
  - case-backup-handoff
  - spc-2026
---

# LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1)

## Pre-8D Triage, 4-Level Escalation Matrix, Two-Clocks Rule & 30s Resumption
Before D0, select the smallest justified container from 9 options: Rejection (unjustified/NTF), 2D (quick fix), 4D/QRQC, Quality History, QDXShortConfirmation, Short-8D, Full-8D (1:n defect split per VDA QDX), DMAIC (chronic scatter), or PSCR (safety/regulatory). In parallel, `8d-initial-escalation-evaluation` computes Customer-Side `Severity = max(Customer Perception 1..4, Effect of Failure 1..4)` x Internal Plant Quality `A & B (1..3)` -> `Escalation Level 0..4` (`PROVISIONAL_MISSING_INPUTS` range when A/B are pending, automatic 9-field English email draft at `Level >= 3`, and `SEND EMAIL WITHOUT ATTACHMENTS` at `Level 4`, always `HUMAN_CONFIRMATION_REQUIRED`).
After > 24 h pause, upload, or container reset, resume in < 30s via `case_briefing.md` or `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` (5-line status card <= 150 words). The Two-Clocks Rule separates Clock 1 (Customer SLA) from Clock 2 (Lab Proof): if Clock 1 expires early, emit a compliant interim 8D (D3 past tense + D4 `[PROVISIONAL]` + dated test plan), never guessed root causes.

## 3-Step Context Understanding Gate & 100% Mathematical Intake Coverage
- 3-Step Context Gate (`ask_user_question`): (1) Persist uploads & turns (`SRC-xxx`, `EV-xxx` with `claim_type`, `INP-xxx`, `[CONTRADICTION]`) in `/mnt/data/cases/<case_id>/case_kb_master.json`; (2) check flat `File Search` KB + optional read-only `spec-research-subagent` (`share_files: false`, text-only `attachments_forwarded: False`) only when part/material/tolerance specs apply; (3) show a 3-line Context Mirror (`Understood`, `Applicable Technical Specs`, `Open Gaps / Contradictions`) + `ask_user_question` (<= 3 options, free-text & 'Not yet decidable' allowed, non-blocking on 24h D3).
- Mathematical Fidelity: `intake_toc_and_context.py` + `verify_fidelity.py` prove 100% numeric invariance and `Lstart-Lend` Nav-Map pointers; `slice_reader.py --mark-consumed` tracks `scan_coverage == 1.0` across PDFs, Ghost Pages, and hidden Excel sheets.

## 7 Native Tools, 11 Modular Skills, 3 Companion Hooks & Optional Spec Subagent
- 7 Native Tools (Zero-LLM-Math): (1) Calculator (L1 arithmetic, denominator > 0), (2) Wolfram (anonymized symbolic distributions & units), (3) Code Interpreter (stateful workspace executing 11 modular skills, `< 800 KiB` `_v01_<sha8>` PNGs, offline), (4) File Search (flat 24-doc KB via `00_kb_navigation_index.json`, Tier-1 first, never active case files), (5) Web Search (anonymized standards/recalls), (6) `ask_user_question` (3-step context gate & sparse choices), (7) Artifacts (sharing off by default until confidentiality check).
- 11 Modular Skills + 3 Companions (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) + 1 optional read-only `spec-research-subagent` (`Technical Specification Research Subagent`, never auto-copying internal specs into customer reports).

## Pure 2-Sheet English Excel, Companion Case Backup Handoff & SQE Wording Shield
- Language & Pure Customer Excel (`8d-vda-aiag-excel-suite`): Chat mirrors the user's language; official VDA/AIAG `.xlsx` exports generate strictly in Engineering English (`en`). Sheet 1 (`8D Report`) holds structured text (with `> 900`-char `display_value` overflow routed cleanly to Sheet 2 unabridged full text) and Sheet 2 (`Attachments`) embeds `< 800 KiB` charts/photos with formula-linked headers and zero internal JSON markers.
- Resilience & Wording Shield: Every 8D export automatically emits `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` for instant resume or cross-agent handoff (plus emergency pure-`.xlsx` rehydration). `8d-customer-wording-and-audit-shield` drafts dry, AI-cliche-free engineering prose without blocking user-supplied references (`SOFT_NUDGE_UNLINKED_REF`, zero policing tone).

## Minitab-Equivalent SPC 2026 / MSA, Causal Status & Partner-Not-Police UX
- Statistical Rigor (`8d-stats-and-msa`): `ddof=1`, 14-distribution MLE ID + 3P boundary degeneracy guard + Box-Cox/Johnson, anti-alert-fatigue default `alarm_profile='standard_rule1'` (Rules 2-8 as calm `diagnostic_hints`), 2026 SPC `.G`/`.Z` + `Cwk` transparency, 6-panel Capability Sixpack PNG, and Crossed 2-Way ANOVA Gage R&R (`alpha=0.25` pooling, `xbar_pct_outside_limits` anti-trap).
- Causal & D4 Co-Creation: Distinguish `REVIEW | VERIFIED | CONFIRMED_BY_TEST | REJECTED_BY_DATA` (`FB` check `Y` strictly on `CONFIRMED_BY_TEST`; `PROPOSED` blocked from D6). In open D4 cases, solicit the QE's Gemba view and co-create 2-3 contrasting physical/systemic hypotheses each paired with a 15-minute shopfloor exclusion test.

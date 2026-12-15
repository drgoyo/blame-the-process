---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "IATF 16949:2016 (10.2.3, 10.2.4, 8.7.1.5, SI 20) / ISO 9001:2026"
  - "VDA Volume 8D (2018) / VDA Volume 4 / VDA Volume 7 QDX / VDA 6.3:2023"
  - "VDA Volume 2 PPA (2026) / VDA Volume 20 AIQM / AIAG-VDA FMEA (2019)"
  - "AIAG Control Plan (2024) / AIAG-VDA SPC (2026) / CQI-20 / CQI-18"
  - "ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026"
retrieval_tags:
  - master-compendium
  - tier-1-operative
  - 100pct-toc-and-user-ledger
  - pre-8d-triage
  - two-clocks-rule
  - seven-tools-ten-skills
  - vda-8d-2018
  - vda-6-3
  - control-plan-2024
  - language-policy
---

# LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1)

## Pre-8D Triage, Two-Clocks Rule & 30-Second Resumption
Before D0, select the smallest justified container from 9 options: Rejection (unjustified/NTF), 2D (quick fix), 4D/QRQC, Quality History, QDXShortConfirmation, Short-8D, Full-8D (with 1:n defect split per VDA QDX), DMAIC (chronic scatter), or PSCR (safety/regulatory). Run 8d-initial-escalation-evaluation in parallel.
After > 24 h pause or new upload, trigger 30-Second Resumption from /mnt/data/case_briefing.md (<= 5 lines / <= 150 words covering discipline, both clocks, delta EV-xxx facts, open gaps, and <= 3 clickable choices). The Two-Clocks Rule separates Clock 1 (Customer SLA: 24h / 3 WD / 10 WD) from Clock 2 (Technical Lab Evidence): if Clock 1 expires before physical proof, emit a compliant interim report (D0-D3 final + D4 [PROVISIONAL] + verification plan), never fabricated causes.

## Mathematical 100% TOC, File Upload & User-Input Context Capture (v1.1.0)
- Two-Pass Intake & Fidelity Proof: Parse every upload (.pdf, .xlsx, .csv, .docx, .md, .txt, .eml, images) non-destructively via intake_toc_and_context.py into /mnt/data/intake/<src_id>_inventory.json and <src_id>_clean.md (embedded Two-Pass Navigation Map Lstart-Lend + <src_id>_nav.md sidecar for >150 pages or >1.8 MiB). Synchronize physical vs. logical PDF offsets ([p.N|pdf:M]), detect Ghost Pages outside TOC bounds, flag <50-alnum pages as OCR_OR_VISION_REQUIRED, and inventory 100% of visible/hidden/veryHidden Excel sheets.
- No-Honor-System Coverage & User-Input Ledger: Verify 100% numeric multiset invariance and Nav-Map line pointers with verify_fidelity.py, slice multi-unit files via slice_reader.py --mark-consumed (scan_coverage == 1.0) before mark_source_complete(), and archive every substantive user turn in user_inputs_ledger (log_user_input -> CONSUMED_100PCT with verified EV-xxx). audit_case() raises CRITICAL blockers on any <1.0 source or pending INP-xxx.

## 7 Native LibreChat Tools, 10 Modular Skills & Optional Subagent
- 7 Native Tools (Zero-LLM-Math): (1) Calculator (L1 PPM/scrap/balance/SLA), (2) Wolfram (symbolic statistics c=0/Weibull/Wilson, physics/units - strictly anonymized), (3) Code Interpreter (/mnt/data Stateful Conversation Workspace executing 10 modular Python skills), (4) File Search (Tier-1 first via 00_kb_navigation_index.json - NEVER query active case uploads via File Search), (5) Web Search (external standards/recalls - strictly anonymized), (6) ask_user_question (sparse 1-click Choice Architecture, max 2-3 options), (7) Artifacts (allow share artifacts for Mermaid/scorecards - remind users to check confidentiality before sharing links).
- 10 Own Skills + 3 Companion Skills: Combine the 10 modular Python skills with optional companion hooks (rethink-context for D4/D5 dead-ends only, pptx-brand-skill for .pptx decks, docx-brand-skill for formal .docx lab/rejection/audit docs) and optional subagent Internal Spec RAG (share_files: false).

## Language Policy & 2-Sheet Standard VDA/AIAG Excel Architecture
- Language Policy: Chat explanations, moderation, and questions always mirror the user's current language. Official VDA/AIAG Excel exports (8d-vda-aiag-excel-suite) are generated in clean Engineering English (en) using sanitized standard templates.
- 2-Sheet 8D Architecture (VDA_AIAG_8D_Report_Template_EN.xlsx): Sheet 1 (8D Report) holds concise structured text (Header + D0-D8) with explicit cross-references ([see Attachment A1: ...]) and zero image clutter. Sheet 2 (Attachments) links header metadata via standard Excel formulas directly to '8D Report' (zero #NAME?), lists numbered blocks A1..An with EV-xxx/SRC-xxx/SHA-256 provenance, and embeds proportional PNG/JPG photos or statistical plots via openpyxl.

## Normative 2026 Anchors, Adaptive L1-L4 & Partner-Not-Police UX
- Standards Alignment: Enforce AIAG-VDA 2019 Action Priority (H/M/L - NEVER obsolete RPN), Control Plan 2024 (Poka-Yoke row, Red-Rabbit frequency, Safe Launch, PTC), VDA Volume 2 PPA 2026 / PPAP triggers, VDA Volume 8D 2-stage rubric (12 columns Basic OK/NOK where 1 NOK = overall NOK + Excellence %), and VDA 6.3:2023 (* and <70%/<80% downgrades + clean-chat Frame-Lock check).
- Adaptive L1-L4 & Creative Co-Creation: Start on L1; escalate to L2-L4 only on data triggers (max 1 primary + 1 slim alternative). After Two-Step De-Anchoring (QE Gemba clue first), offer 2-3 creative D4 contrast hypotheses ([HYPOTHESIS] + 15-30 min test) and graduated D5 CQI-18/TRIZ options ([PROPOSAL | PENDING_HUMAN_REVIEW]). Keep Draft-First (80% working draft), max 2-3 bundled questions, 4 objective Hard Stops with Explainable Friction, zero employee profiling (EU AI Act / OWASP LLM 2026).

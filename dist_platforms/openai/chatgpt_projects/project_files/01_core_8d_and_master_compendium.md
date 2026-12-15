<!-- NAV_MAP_START -->
# Core 8D Triage, Two-Clocks Rule, 100% Context Capture & Orchestration
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0` | **Source Docs:** `5`

| Unit ID | Topic | Lines | ~Tokens |
| --- | --- | --- | --- |
| `kb:sec_01` | LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1) | `L14-L36` | ~1228 |
| `kb:sec_02` | Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing | `L37-L61` | ~655 |
| `kb:sec_03` | D0-D8 Automotive Method Catalog & Quality Gate Criteria | `L62-L79` | ~702 |
| `kb:sec_04` | 7-Tool, 10+3 Skill & Optional Subagent Orchestration Architecture | `L80-L101` | ~776 |
| `kb:sec_05` | D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook | `L102-L122` | ~640 |
<!-- NAV_MAP_END -->

## [UNIT:kb:sec_01] LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1) (`00_llm_master_compendium_8d_and_quality.md`)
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
<!-- UNIT_END:kb:sec_01 -->
## [UNIT:kb:sec_02] Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing (`01_pre8d_triage_and_l1_l4_routing.md`)
# Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing

## Pre-8D Container Selection & 1:n Defect Splitting
Select the smallest effective problem-solving container before starting D0 so teams avoid administrative overload:
1. Rejection: Unjustified claim or NTF confirmed by specification/MSA verification.
2. 2D / Quick Fix or 4D / QRQC: Localized internal or minor single-point deviation contained immediately.
3. Quality History / QDXShortConfirmation / Short-8D: Recurring low-severity administrative tracking or single-shipment logistics deviation.
4. Full-8D: Customer functional/line-disruption complaint or chronic defect requiring full RCO/RCE root cause analysis. Split multi-defect complaints into 1:n independent sub-cases per VDA Volume 7 QDX.
5. DMAIC / PSCR: Chronic process scatter (> 10% scrap/long-term Cpk gap) triggers DMAIC; safety/regulatory/homologation risk immediately triggers PSCR.

## Two-Clocks Rule & 30-Second Async Resumption
Never conflate OEM portal deadlines with physical root-cause readiness:
- Clock 1 (Customer SLA Clock): Governs D3 containment and initial submission windows (typically 24h alert, 3 WD containment, 10 WD systemic update).
- Clock 2 (Technical Evidence Clock): Governs teardown, metallography, MSA, and physical switch-on/off trials.
- Interim Rule: When Clock 1 expires before Clock 2 finishes, deliver D0-D3 final plus D4 marked [PROVISIONAL] with dated test milestones.
- 30-Second Resumption: Upon session return (> 24h pause or new file upload), summarize /mnt/data/case_briefing.md in <= 5 lines (discipline, both clocks, delta EV-xxx facts, open blockers, max 3 options).

## 3-Gate Adaptive Tool Escalation (L1 to L4)
Start every case on L1 and escalate only when complexity triggers require deeper methods (max 1 primary recommendation + 1 slim alternative):
- Gate 1 (L1 Default): 5W2H, G8D state fork ('Something Changed' vs. 'Never Been There'), ERA/D3 stock mass balance, Calculator PPM, separate 5-Why RCO/RCE.
- Gate 2 (L2 Standard 8D): Triggered by multi-lot/multi-shift ambiguity -> Kepner-Tregoe IS/IS-NOT, Pareto/defect map, 6M Ishikawa, CQI-18 Poka-Yoke.
- Gate 3 (L3 Statistical): Triggered by measurement dispute, scatter, or multiple factors -> MSA Type 1 / VDA 5, Cohen's Kappa, SPC + Shapiro-Wilk, Welch-t/MWU/Fisher/FDR, Shainin Red X.
- Gate 4 (L4 Crisis / Field / Safety): Risk Assessment v3.1 (5x5 + Wilson + PSCR), VDA Field Failure Analysis (NTF), FTA, Weibull, c=0 sampling, DoE / Causal ML.
<!-- UNIT_END:kb:sec_02 -->
## [UNIT:kb:sec_03] D0-D8 Automotive Method Catalog & Quality Gate Criteria (`02_d0_to_d8_automotive_tool_catalog.md`)
# D0-D8 Automotive Method Catalog & Quality Gate Criteria

## D0 to D3: Preparation, Team, Problem Definition & Containment
- D0 (Preparation): Perform Pre-8D triage, emergency response actions (ERA), and initial escalation evaluation (8d-initial-escalation-evaluation).
- D1 (Team): Assign cross-functional team (Champion, Production, Engineering, Quality, Maintenance/Logistics) — avoid single-person 8Ds.
- D2 (Problem Description): Build factual 5W2H and Kepner-Tregoe IS/IS-NOT (Distinctions & Changes). Verify measurement capability FIRST using MSA Type 1 (Cg/Cgk >= 1.33, Q_MS <= 15%) or VDA 5 Gage R&R (%GRR <= 10% capable, <= 30% conditional) and Cohen's Kappa (>= 0.75) for visual inspection. Check VDA NTF criteria on field returns.
- D3 (Containment): Account for 100% of suspect population N0 across Plant -> Warehouse -> In-Transit -> OEM Plant -> Consignment -> Field. Never use future tense ('will be sorted'); verify clean-point marking and rework risk (IATF 8.7.1.5).

## D4 to D5: Root Cause Separation & Error-Proofing Selection
- D4 (Root Cause Analysis): Rate all 6M categories (HIGH/MEDIUM/LOW evidence); >= 2 LOW/empty categories require a Gap Report. Maintain strict separation between Occurrence (RCO) and Escape / Non-Detection (RCE), drilling both down to Technical and Systemic causes. Validate every chain bottom-up ('Because Why N, therefore Why N-1') and prove correlation with physical switch-on/off trials.
- D5 (Permanent Corrective Actions): Enforce 1:1 mapping from verified RCO/RCE to technical actions. Apply CQI-18 Poka-Yoke hierarchy (Elimination > Prevention > Detection) and verify detection fixes with Red-Rabbit challenge parts. Check VDA Volume 2 PPA (2026) / AIAG PPAP notification triggers and run side-effect risk checks before cut-in.

## D6 to D8: Quantitative Validation, Systemic Prevention & Closure
- D6 (Implementation & Validation): Record exact serial/lot cut-in and validate effectiveness quantitatively using c=0 sampling plans (Binomial n=[59, 149, 299, 598] at 95% confidence for p=[5%, 2%, 1%, 0.5%] or Hypergeometric for finite lots), SPC capability (Cpk >= 1.33/1.67), and Fisher/Welch pre/post hypothesis tests. NEVER close D3 containment until D6 quantitative proof passes.
- D7 (Prevention): Update DFMEA/PFMEA using AIAG-VDA 2019 Action Priority (H/M/L - never RPN), update AIAG Control Plan 2024 (Poka-Yoke row, Red-Rabbit frequency, Safe Launch, PTC), and complete horizontal Read-Across (Yokoten) across sister lines/plants.
- D8 (Closure): Score complete report against VDA Volume 8D rubric, perform fresh-context VDA 6.3 review for critical OEM reports, archive Lessons Learned, and record human sign-off.
<!-- UNIT_END:kb:sec_03 -->
## [UNIT:kb:sec_04] 7-Tool, 10+3 Skill & Optional Subagent Orchestration Architecture (`03_seven_tool_and_skill_orchestration.md`)
# 7-Tool, 10+3 Skill & Optional Subagent Orchestration Architecture

## 7 Native LibreChat Tools & Capabilities (Role Purity)
1. Calculator: L1 instant arithmetic (PPM, scrap %, D3 quick balance, SLA day deltas) without Python latency.
2. Wolfram: Symbolic math, c=0 Binomial/Hypergeometric, Weibull, physics/unit conversions, cross-checks. STRICT ANONYMIZATION: numerical variables only.
3. Code Interpreter (/mnt/data): Stateful Conversation Workspace (>= v0.8.8) ingesting 100% of active case uploads into /mnt/data/case_kb_master.json and running the 10 modular skills offline without runtime pip install.
4. File Search (pgvector RAG): Persistent methodology & standards reference via 00_kb_navigation_index.json. NEVER query active uploaded case files via File Search.
5. Web Search: Public IATF SIs, OEM CSR updates, KBA/NHTSA recalls, public specs. STRICT ANONYMIZATION: never send customer/part/measurement/claim data.
6. ask_user_question: Sparse 1-click Choice Architecture (max 2-3 options).
7. Artifacts (allow share artifacts): Live Mermaid diagrams, briefings, scorecards — always include confidentiality verification reminder before link sharing.

## 10 Modular Skills + 3 Companion Skills + Optional Internal Spec RAG
- 10 Modular LibreChat Skills (coupled via /mnt/data/case_kb_master.json + case_briefing.md): 8d-case-core, 8d-initial-escalation-evaluation, 8d-multimodal-vision-inspector, 8d-rca-ishikawa-5why, 8d-stats-and-msa, 8d-fmea-cp-ppf-advisor, 8d-report-auditor-and-scorer, 8d-vda63-process-auditor, 8d-vda-aiag-excel-suite, and automotive-risk-assessment-v3.
- 3 Optional LibreChat Companion Skills: (1) rethink-context (activate ONLY on D4 dead-ends, Frame-Lock, D5 trade-offs, or Pre-D8 Premortem — NEVER on simple L1 cases or 24h D3 urgency), (2) pptx-brand-skill (executive escalation / review .pptx decks), (3) docx-brand-skill (formal .docx teardown, lab, rejection, or audit reports).
- Optional Subagent (Internal Spec RAG, share_files: false): Optional enterprise RAG/MCP connector for proprietary product/material specification lookups during D2, D4, D5, or Risk Assessment.

## Anti-Dilution RAG Retrieval Strategy (Tier-1 Before Tier-2)
Large standards summaries in pgvector can dilute concise operative workflows during semantic top-k retrieval. Therefore, 00_kb_navigation_index.json classifies every KB document into two retrieval tiers:
- TIER_1_OPERATIVE: Master Compendium, Pre-8D Triage, Tool Catalog, 7-Tool Orchestration, Ishikawa/Vision Playbook, OEM CSR Timelines, VDA 8D Scoring Criteria, CQI-18 Guide, Risk Assessment Methodology/Scales/Rules, and UX Playbooks. Always query Tier-1 documents first using targeted retrieval_tags and precision_queries.
- TIER_2_FULL_STANDARD: Detailed normative reference guides (IATF/ISO 9001, VDA Complaint/QDX, VDA Field/NTF, VDA Lessons Learned, AIAG CQI-20, VDA 6.3 P6/P7, Legal/TISAX/VDA 20). Escalate to Tier-2 when specific clause criteria or audit checklists are needed.
<!-- UNIT_END:kb:sec_04 -->
## [UNIT:kb:sec_05] D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook (`04_ishikawa_5why_mermaid_and_vision_playbook.md`)
# D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook

## 6M Evidence Governance, KT IS/IS-NOT & Reverse Logic
- 6M Evidence Governance: Rate all 6 branches (Man, Machine, Method, Material, Measurement, Milieu / Management) as HIGH, MEDIUM, or LOW evidence via rca_validator.py. Two or more LOW/empty categories automatically trigger a mandatory D4 Gap Report.
- Separate 3-Legged Chains: Document RCO (Occurrence) technical + systemic chains separately from RCE (Escape / Non-Detection) technical + systemic chains, plus Systemic QMS prevention.
- Reverse-Logic Verification: Read every 5-Why step bottom-up ('Because Why N, therefore Why N-1'). Any logical leap fails validation.
- Kepner-Tregoe IS/IS-NOT: Capture Distinctions (what is unique to the failing stream) and Changes (what changed before onset) before locking D4.

## Mermaid Diagram Rules (Safe Syntax & 44-Char Labels)
Generate diagrams via mermaid_8d.py for live rendering in LibreChat Artifacts:
- Ishikawa + 5-Why Hybrid: Use `flowchart RL` with Slate styling (`#253746` problem node, `#fff3cd` gap highlight). Group causes cleanly under M1..M6 subgraphs and attach WHY_RCO / WHY_RCE chains.
- Fault Tree Analysis (FTA): Use `flowchart TD` with explicit AND / OR gate nodes for multi-factor safety or failure-path modeling.
- Syntax Safety: Keep all node labels <= 44 characters, quote labels inside brackets/braces, convert `<` and `>` to parentheses, and forbid raw HTML tags (`<br>`).

## Multimodal Vision Inspector Guardrails (Observation vs. Hypothesis)
Classify every uploaded visual as DAMAGE_PHOTO, METALLOGRAPHY_MICROSECTION, TECH_DRAWING_GDT, SCHEMATIC_PROCESS_FLOW, or MEASUREMENT_PLOT:
1. VISUAL_OBSERVATION (status='VERIFIED'): Strictly objective visual facts (location, dimensions if scaled, fracture morphology, verbatim tolerances). Unreadable marks MUST read `[UNREADABLE - MANUAL INSPECTION REQUIRED]`. Speculative causal words ('caused by', 'operator error', 'root cause is') are blocked in Python via ValueError.
2. DERIVED_HYPOTHESIS (status='HYPOTHESIS'): Must reference at least one EV-xxx ID via `derived_from_ev_ids` and specify a physical `verification_required` test. Cannot be stored as VERIFIED.
3. Image Integrity: Never alter originals generatively; use lossless quadrant crops (image_prep.py) for dense drawings and embed cropped/plot PNGs onto Sheet 2 ('Attachments') of the 8D Excel report.
<!-- UNIT_END:kb:sec_05 -->

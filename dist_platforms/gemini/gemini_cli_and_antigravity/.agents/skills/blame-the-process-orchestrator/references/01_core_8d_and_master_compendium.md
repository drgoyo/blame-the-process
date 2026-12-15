<!-- NAV_MAP_START -->
# Core 8D Triage, 3-Step Context Gate, SPC/MSA Sixpack, Causal Status & Orchestration
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0` | **Source Docs:** `7`

| Unit ID | Topic | Lines | ~Tokens |
| --- | --- | --- | --- |
| `kb:sec_01` | LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1) | `L16-L38` | ~1218 |
| `kb:sec_02` | Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing | `L39-L63` | ~657 |
| `kb:sec_03` | D0-D8 Automotive Method Catalog & Quality Gate Criteria | `L64-L81` | ~713 |
| `kb:sec_04` | 7-Tool, 11+3 Skill & Technical Specification Subagent Orchestration | `L82-L103` | ~746 |
| `kb:sec_05` | D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook | `L104-L122` | ~606 |
| `kb:sec_06` | Minitab-Equivalent Capability Sixpack, 14-Distribution ID & Crossed Gage R&R Guide | `L123-L140` | ~770 |
| `kb:sec_07` | Causal Evidence Statuses, Fishbone Check Logic, Pure 2-Sheet Excel & Case Backup Handoff | `L141-L158` | ~676 |
<!-- NAV_MAP_END -->

## [UNIT:kb:sec_01] LLM Master Compendium: Automotive 8D, Risk Assessment & Quality Engineering (Tier 1) (`00_llm_master_compendium_8d_and_quality.md`)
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
<!-- UNIT_END:kb:sec_01 -->
## [UNIT:kb:sec_02] Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing (`11_pre8d_triage_and_l1_l4_routing.md`)
# Pre-8D Triage, Two-Clocks Rule & 3-Gate Adaptive L1-L4 Routing

## Pre-8D Container Selection & 1:n Defect Splitting
Select the smallest effective problem-solving container before starting D0 so teams avoid administrative overload:
1. Rejection: Unjustified claim or NTF confirmed by specification and MSA verification.
2. 2D / Quick Fix or 4D / QRQC: Localized internal or minor single-point deviation contained immediately.
3. Quality History / QDXShortConfirmation / Short-8D: Recurring low-severity tracking or single-shipment logistics deviation.
4. Full-8D: Customer functional or line-disruption complaint requiring full RCO/RCE root cause analysis. Split multi-defect notifications into 1:n independent sub-cases per VDA Volume 7 QDX.
5. DMAIC / PSCR: Chronic process scatter triggers DMAIC; safety, regulatory, or homologation risk immediately triggers PSCR.

## Two-Clocks Rule & 30-Second Async Resumption
Never conflate customer portal deadlines with physical root-cause readiness:
- Clock 1 (Customer SLA Clock): Governs D3 containment and portal update windows (e.g., 24h initial containment, 3 WD verified stock balance, 10 WD systemic update).
- Clock 2 (Technical Evidence Clock): Governs teardown, metallography, MSA, and physical switch-on/off verification.
- Interim Rule: When Clock 1 expires before Clock 2 finishes, deliver D0-D3 in past tense plus D4 marked `[PROVISIONAL]` with leading working hypothesis, excluded `REJECTED_BY_DATA` paths, and dated test milestones.
- 30-Second Resumption: Upon session return or `Case_Backup_Handoff.md` upload, render a 5-line status card (`<= 150` words) covering discipline, Clock 1/2, coverage bar, delta `EV-xxx`, and next leverage action.

## Adaptive L1 to L4 Method Escalation
Start every case on L1 and escalate only when complexity triggers require deeper methods (max 1 primary recommendation + 1 slim alternative):
- L1 (Default): 5W2H, change-point check, ERA/D3 stock mass balance, Calculator PPM, separate 5-Why RCO/RCE.
- L2 (Standard 8D): Multi-lot or multi-shift ambiguity -> Kepner-Tregoe IS/IS-NOT, Pareto/defect map, 6M Ishikawa, CQI-18 Poka-Yoke.
- L3 (Statistical): Measurement dispute, skewed scatter, or multi-factor interaction -> Crossed ANOVA Gage R&R / VDA 5, 14-distribution Capability Sixpack (`standard_rule1`), Welch-t/MWU/Fisher/FDR, Shainin Red X.
- L4 (Crisis / Field / Safety): 4-module Risk Assessment v3.1 (5x5 + Wilson + PSCR), VDA Field Failure Analysis (NTF), FTA, Weibull, `c=0` sampling, DoE.
<!-- UNIT_END:kb:sec_02 -->
## [UNIT:kb:sec_03] D0-D8 Automotive Method Catalog & Quality Gate Criteria (`12_d0_to_d8_automotive_tool_catalog.md`)
# D0-D8 Automotive Method Catalog & Quality Gate Criteria

## D0 to D3: Preparation, Team, Problem Definition & Containment
- D0 (Preparation): Run Pre-8D triage, emergency response actions (ERA), and 4-level escalation (`8d-initial-escalation-evaluation`).
- D1 (Team): Assign cross-functional roles (Champion, Team Lead, Manufacturing, Process Engineering, Quality, Metrology/Logistics).
- D2 (Problem Description): Build factual 5W2H and Kepner-Tregoe IS/IS-NOT (Distinctions & Changes). Validate measurement capability FIRST via Crossed 2-Way ANOVA Gage R&R (`alpha=0.25` pooling, `xbar_pct_outside_limits >= 50%`), Type 1 (`Cg/Cgk >= 1.33`), ISO 22514-7 / VDA 5 (`%Q_MS/%Q_MP`), or Attribute Agreement Kappa (`>= 0.75`).
- D3 (Containment): Account for 100% of suspect population N0 across Plant -> Warehouse -> In-Transit -> Customer Plant -> Consignment -> Field in strict past tense, with verified physical clean-point part/label marking and IATF 8.7.1.5 rework review.

## D4: Co-Creation, 14-Distribution Capability Sixpack & SPC 2026 Calibration
- D4 Qualitative & Co-Creation: Rate all 6M branches (`HIGH`/`MEDIUM`/`LOW`/`NONE`), keep RCO and RCE chains strictly separate, and avoid single instant 'Beautiful 8D' guesses — co-create 2-3 contrasting hypotheses each paired with a 15-minute shopfloor exclusion test, preserving disproven paths as `REJECTED_BY_DATA`.
- D4 Statistical (`8d-stats-and-msa`): Fit 14 distributions (`ddof=1`, Stephens/bootstrap AD p-values, 3P-vs-2P LRT + 3P MLE degenerate boundary guard falling back to 2P/Johnson) + Box-Cox & Johnson (`SU/SB/SL`). Default `alarm_profile='standard_rule1'` prevents alert fatigue (only Rule 1 `>3 sigma` flags instability; Rules 2-8 surface as calm `diagnostic_hints`). Report classical `Cp/Cpk/Pp/Ppk` alongside harmonized 2026 SPC notation (`.G` ISO 22514-2 quantile vs. `.Z` Z-score + `Cwk` within/centering index) and `< 800 KiB` Sixpack PNGs.

## D5 to D8: Error-Proofing, Quantitative Validation, Systemic Prevention & Closure
- D5 (Permanent Corrective Actions): Map 1:1 to confirmed RCO/RCE using CQI-18 hierarchy (Elimination > Prevention > Automated Detection) + Red-Rabbit challenge parts, VDA 2 PPA / PPAP trigger review, and side-effect check.
- D6 (Validation): Block `PROPOSED` actions from D6 completion; require implementation evidence plus quantitative `c=0` Binomial/Hypergeometric or Sixpack capability proof before exiting D3.
- D7 & D8 (Prevention & Closure): Update PFMEA (`AIAG-VDA 2019 AP H/M/L`), Control Plan 2024 (with explicit `cp_reference`), and horizontal Read-Across across sister lines/plants; audit all 12 VDA 8D columns, export pure 2-sheet `.xlsx` + companion `Case_Backup_Handoff.md`, and obtain human sign-off.
<!-- UNIT_END:kb:sec_03 -->
## [UNIT:kb:sec_04] 7-Tool, 11+3 Skill & Technical Specification Subagent Orchestration (`13_seven_tool_and_skill_orchestration.md`)
# 7-Tool, 11+3 Skill & Technical Specification Subagent Orchestration

## 7 Native Tools & Capabilities (Role Purity & Sandbox Hygiene)
1. Calculator: L1 instant arithmetic (PPM, scrap %, D3 quick balance, SLA day deltas) when denominator > 0.
2. Wolfram: Symbolic math, `c=0` Binomial/Hypergeometric, Weibull, Wilson, unit conversions — strictly anonymized numeric payloads.
3. Code Interpreter (`/mnt/data/cases/<case_id>/`): Offline Stateful Conversation Workspace executing 11 modular skills (22 scripts), versioned `_v01_<sha8>` filenames, `< 800 KiB` inline PNGs, zero runtime `pip install` (use regular persistent chat rather than Temporary Chat for multi-day cases).
4. File Search (`pgvector`): Flat 24-doc standards & methodology KB via `00_kb_navigation_index.json` (0 subfolders; never upload live case files).
5. Web Search: Anonymized external standards/recall lookup.
6. `ask_user_question`: 3-Step Context Understanding Gate & sparse <= 3-option choices (free-text & 'Not yet decidable' always permitted).
7. Artifacts: Live Mermaid, status cards, scorecards (sharing disabled by default until confidentiality clearance).

## 11 Modular Skills, 3 Companion Hooks & Optional Spec Research Subagent
- 11 Modular `agentskills.io` Skills: `8d-case-core`, `8d-initial-escalation-evaluation`, `8d-multimodal-vision-inspector`, `8d-rca-ishikawa-5why`, `8d-stats-and-msa`, `8d-fmea-cp-ppf-advisor`, `8d-report-auditor-and-scorer`, `8d-vda63-process-auditor`, `8d-customer-wording-and-audit-shield`, `8d-vda-aiag-excel-suite`, and `automotive-risk-assessment-v3`.
- 3 Optional Companion Skills: `rethink-context` (ONLY D4 dead-ends, Frame-Lock, D5 trade-offs, Pre-D8 Premortem — never L1 or 24h D3), `pptx-brand-skill`, `docx-brand-skill`.
- Single Optional Subagent (`spec-research-subagent` / `Technical Specification Research Subagent`, `share_files: false`): Canonical 9-field text-only handoff (`attachments_forwarded: False` strips binary/image objects to prevent multimodal crashes; graceful `UNAVAILABLE` fallback; internal spec thresholds are never auto-copied into external customer reports).

## Anti-Dilution Flat RAG Retrieval Strategy (Tier-1 Before Tier-2)
All 24 Markdown guides live in a single flat folder (`02_file_search_kb/`, 0 subfolders) for one-shot multi-select upload across LibreChat and Open WebUI:
- `TIER_1_OPERATIVE` (18 docs): Master Compendium (`00_`), Core 8D & Statistical/Causal/Excel Playbooks (`11_..16_`), VDA 8D Scoring (`22_`), CQI-18 (`27_`), VDA 6.3 & Core Tools (`28_`), Customer CSR Timelines (`41_`), Risk & 4-Level Escalation (`51_..54_`), and Partner-UX & SQE Wording Shield (`61_..63_`). Always query Tier-1 first.
- `TIER_2_FULL_STANDARD` (6 docs): Detailed clean-room clause summaries (`21_`, `23_`, `24_`, `25_`, `26_`, `42_`). Escalate to Tier-2 when clause-level criteria are needed.
<!-- UNIT_END:kb:sec_04 -->
## [UNIT:kb:sec_05] D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook (`14_ishikawa_5why_mermaid_and_vision_playbook.md`)
# D4 Ishikawa 6M, 3-Legged 5-Why, Mermaid & Multimodal Vision Playbook

## 6M Evidence Governance, KT IS/IS-NOT & Reverse Logic
- 6M Evidence Governance: Rate all 6 branches (`Man`, `Machine`, `Method`, `Material`, `Measurement`, `Milieu`) as `HIGH`, `MEDIUM`, `LOW`, or `NONE` via `rca_validator.py`. Two or more `LOW`/empty categories trigger a mandatory D4 Gap Alert.
- Separate 3-Legged Chains: Document Occurrence (`RCO`) technical + systemic chains separately from Escape / Non-Detection (`RCE`, bound to Control Plan `cp_reference`) technical + systemic chains.
- Reverse-Logic Verification & D4 Co-Creation: Read every 5-Why step bottom-up ('Because Why N, therefore Why N-1'). When causality is still open, offer 2-3 contrasting mechanisms each with a 15-minute shopfloor exclusion test.

## Mermaid Syntax Safety & Local Matplotlib Fishbone Fallback
Generate diagrams via `mermaid_8d.py` for live rendering in Artifacts and Sheet-2 Excel embedding:
- Ishikawa + 5-Why Hybrid: `flowchart RL` with Slate styling (`#253746` problem node, `#fff3cd` gap highlight, `<= 44`-char quoted node labels, zero raw HTML tags).
- Local Fishbone PNG Fallback: Because offline sandboxes cannot call external Mermaid CDNs or `npx`, `render_native_matplotlib_fishbone_png()` deterministically renders a crisp 6M Fishbone PNG (`< 800 KiB`, `_v01_<sha8>.png`) via local `matplotlib` whenever native Mermaid rasterization is unavailable (`MERMAID_RENDER_UNAVAILABLE`).

## Multimodal Vision Inspector Guardrails (Observation vs. Hypothesis)
Classify every uploaded visual as `DAMAGE_PHOTO`, `METALLOGRAPHY_MICROSECTION`, `TECH_DRAWING_GDT`, `SCHEMATIC_PROCESS_FLOW`, or `MEASUREMENT_PLOT`:
1. `VISUAL_OBSERVATION`: Strictly objective visual facts (location, dimensions if scaled, fracture morphology, verbatim tolerances; starts `UNREVIEWED` until human confirmation or explicit `VERIFIED` parameter). Illegible marks MUST read `[UNREADABLE - MANUAL INSPECTION REQUIRED]`. Causal speculation ('caused by', 'operator error') raises `ValueError`.
2. `DERIVED_HYPOTHESIS` (`status='HYPOTHESIS'`): Must link `derived_from_ev_ids` and specify a concrete `verification_required` test.
3. Image Integrity: Never alter originals generatively; use lossless 2x2 quadrant crops (`image_prep.py`).
<!-- UNIT_END:kb:sec_05 -->
## [UNIT:kb:sec_06] Minitab-Equivalent Capability Sixpack, 14-Distribution ID & Crossed Gage R&R Guide (`15_capability_sixpack_and_msa_guide.md`)
# Minitab-Equivalent Capability Sixpack, 14-Distribution ID & Crossed Gage R&R Guide

## Exact Sigma Estimators, 14-Distribution MLE ID & 3P Boundary Guard
`8d-stats-and-msa` (`spc_minitab_engine.py`) replicates industry-standard / Minitab capability mathematics using pure `numpy`/`scipy`/`matplotlib` (`ddof=1` across 100% of sample SD calculations):
- Within & Between/Within Sigma: Exact AIAG/Minitab constants `n=2..25` + exact gamma `c4(df+1)`; `average_mr`, `median_mr`, `mssd` (`n=1`); `pooled_sd`, `rbar`, `sbar` (`n>1`); plus Between/Within variance decomposition (`sigma_total = sqrt(sigma_within^2 + sigma_between^2)`).
- 14-Distribution ID & Transformations: Fits Normal, Lognormal (2P/3P), Exponential (1P/2P), Weibull (2P/3P), Gamma (2P/3P), Logistic, Loglogistic (2P/3P), Smallest/Largest Extreme Value + Box-Cox and Chou (1998) Johnson (`SU/SB/SL`).
- 3P MLE Degenerate Boundary Guard: Rejects boundary-hugging 3P fits (`loc -> min(x)` or extreme shape explosion -> `DEGENERATE_BOUNDARY_REJECTED`) and falls back automatically to stable 2P / Johnson models so `Ppk` is never `NaN` or `Inf`.

## Anti-Alert-Fatigue Special Causes & 2026 Harmonized SPC Reading (.G / .Z / Cwk)
- Anti-Alert-Fatigue Default (`alarm_profile='standard_rule1'`): Applying all 8 Nelson rules simultaneously on auto-correlated shopfloor streams inflates false alarms. By default, only Rule 1 (`> 3 sigma`) sets `PROVISIONAL_UNSTABLE_PROCESS`; hits on Rules 2-8 (including Test 7 hugging-centerline stratification anti-trap and Test 8 bimodal mixture hint) surface calmly in non-blocking `diagnostic_hints[]` (`'aiag_core'` Rules 1-3 and `'full_nelson_8'` remain selectable).
- Harmonized 2026 SPC & ISO 22514-2 Framing (`spc_msa_interpreter.py`): Reports classical `Cp/Cpk` and `Pp/Ppk` (95% CIs, Observed/Expected PPM) alongside `aiag_vda_2026_view` highlighting Overall capability with explicit method suffix (`.G` ISO 22514-2 quantile `0.135%/99.865%` vs. `.Z` equivalent normal score) and `Cwk` as internal short-term/centering diagnostic. Untransformed non-normal streams never fabricate normal `Cp/Cpk`.

## Crossed 2-Way ANOVA Gage R&R, VDA 5 & Anti-Trap Interpretation
`msa_anova.py` executes balanced Crossed 2-Way ANOVA Gage R&R (`Part`, `Operator`, `Part*Operator`, `Repeatability`):
- Interaction Pooling: Pools `Part*Operator` into Equipment Repeatability automatically when `p_interaction >= 0.25` (matching Minitab's `alpha_to_remove = 0.25`), reporting `%Contribution` (variance: `<1%` capable, `1-9%` conditional, `>9%` unacceptable), `%StudyVar` & `%Tolerance` (`6*SD`: `<10%`, `10-30%`, `>30%`), and truncated AIAG `ndc >= 5`.
- Xbar Chart Discrimination Anti-Trap: Unlike process SPC charts, an MSA Xbar chart is GOOD only when **`>= 50%` of part averages fall OUTSIDE the Repeatability UCL/LCL** (`xbar_pct_outside_limits >= 50%`), proving the gauge distinguishes part-to-part variation above measurement noise.
<!-- UNIT_END:kb:sec_06 -->
## [UNIT:kb:sec_07] Causal Evidence Statuses, Fishbone Check Logic, Pure 2-Sheet Excel & Case Backup Handoff (`16_causal_evidence_status_and_excel_projection_guide.md`)
# Causal Evidence Statuses, Fishbone Check Logic, Pure 2-Sheet Excel & Case Backup Handoff

## Separation of Observation, Source Statement, Hypothesis & Empirical Proof
Inside `case_kb_master.json`, evidence claims and D4 root-cause maturity are tracked separately:
- Evidence `claim_type`: `OBSERVATION` (measured/direct fact), `SOURCE_STATEMENT` (an email/person claims 'X caused it' — proves the statement occurred, NOT causal truth), `HYPOTHESIS` (unproven mechanism), `UNKNOWN`.
- D4 Cause Status (`register_d4_cause`): `REVIEW` (open hypothesis), `VERIFIED` (precondition documented, causal trial still pending), `CONFIRMED_BY_TEST` (requires resolvable `test_evidence_refs` from switch-on/off or lab proof), `REJECTED_BY_DATA` (disproven by counter-evidence — preserved in the ledger and Clock-1 interim 8Ds as ruled-out dead-ends).

## Action Status Gates, Fishbone Y/N/? Mapping & Verbal Test Partner Bridge
- Action Lifecycle (`D3/D5/D6/D7`): `PROPOSED -> REPORTED -> IMPLEMENTED -> VERIFIED`. Hard rule: `PROPOSED` ideas are blocked from exporting as completed D6 validations.
- Fishbone Check Mapping (`map_cause_to_fb_check`): `Y` strictly for `CONFIRMED_BY_TEST` with valid `test_evidence_refs`; `N` strictly for `REJECTED_BY_DATA`; `?` for all other states (`VERIFIED` alone never maps to `Y`).
- Supportive Partner Bridge (`build_verbal_test_partner_bridge`): When a QE verbally reports a successful shopfloor trial without an uploaded lab PDF yet, never block coldly — offer to log the verbal record with date/owner as `INP-xxx` or stage the branch as `VERIFIED (?)` with `[Lab report pending]`.

## Pure 2-Sheet English Excel Projection & Separate Case_Backup_Handoff.md
`export_8d_suite.py` guarantees external customer workbook purity while preserving 100% session resilience:
1. Dynamic Anchor & Overflow Protection: Verifies Sheet-1 field anchors before writing; texts `> 900` chars write an evidence-preserving summary on Sheet 1 (`8D Report`) and automatically place 100% unabridged `full_text` on Sheet 2 (`Attachments`), neutralizing formula-injection prefixes (`= + - @ \t \r`) and scaling PNGs `< 800 KiB`.
2. Pure Customer `.xlsx` + Companion Handoff (`export_case_backup_handoff`): Sheet 1 & Sheet 2 contain zero internal JSON markers (`customer_excel_pure: True`). Instead, a separate `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` provides a 30s resumption card, Continue-in-Other-Agent summary, and SHA-256 JSON snapshot (with emergency fallback rehydration directly from pure `.xlsx` files).
<!-- UNIT_END:kb:sec_07 -->

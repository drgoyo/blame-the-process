#!/usr/bin/env python3
"""Generate agentskills.io-compliant SKILL.md manifests, assemble all 11 modular skills, pack 11 + 1 ZIPs, and validate.

Enforces the strict cross-platform agentskills.io intersection (LibreChat, Google Gemini Skills,
OpenAI ChatGPT Skills/Plugins & Codex CLI, Anthropic Claude Custom Skills & Claude Code, Open WebUI >= v0.12.0):
- `name`: 1-64 chars, `^[a-z0-9]+(-[a-z0-9]+)*$`, matches folder name, never contains "claude" or "anthropic".
- `description`: strictly `<= 200` characters with primary semantic triggers in the first 90 characters and `"Do not use for..."` exclusion trigger.
- `SKILL.md`: body `<= 500` lines, clean `scripts/` and `references/` in every skill, zero hidden/compiled files or symlinks.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

import yaml

AUTHOR = "drgoyo"
LICENSE = "MIT"
SKILL_VERSION = "1.5.0"

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_ROOT = REPO_ROOT / "dist_librechat"
SKILLS_BASE = DIST_ROOT / "03_librechat_skills"
SCRIPTS_SRC = SKILLS_BASE / "scripts"
REFS_SRC = SKILLS_BASE / "references"
TEMPLATES_SRC = REFS_SRC / "templates"
SKILLS_OUT = SKILLS_BASE / "skills"
DIST_LICENSE = DIST_ROOT / "LICENSE"

MIN_LIBRECHAT_VERSION = "v0.8.8"
REC_LIBRECHAT_VERSION = "v0.8.9"
FEATURES_CODE = [
    "Agent Skills (SKILL.md, >= v0.8.6)",
    "Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)",
    "Stateful Code Sessions - Conversation Workspace (>= v0.8.8)",
]

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
EXCLUDED_FILE_NAMES = frozenset({".DS_Store", "Thumbs.db"})
EXCLUDED_PARTS = frozenset({"__pycache__", "__MACOSX", ".pytest_cache"})
EXCLUDED_SUFFIXES = frozenset({".pyc", ".pyo", ".pyd"})

SKILL_SPECS: list[dict[str, Any]] = [
    {
        "name": "8d-case-core",
        "description": "8D case state, 100% TOC/file/turn intake, 3-step context gate, backup handoff & rehydration in /mnt/data. Do not use for SPC/MSA math or customer wording scans.",
        "standards_mapped": ["IATF 16949:2016 (10.2.3)", "VDA Volume 8D (2018)", "VDA Volume 7 QDX", "OWASP LLM01:2026"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run case_kb_manager.py, intake_toc_and_context.py, slice_reader.py, and verify_fidelity.py in /mnt/data."},
        ],
        "optional_tools": [
            {"tool": "file_search", "purpose": "Resolve flat 24-file KB references via references/kb_index.json (never query active uploads via File Search)."},
            {"tool": "ask_user_question", "purpose": "Run the 3-Step Context Understanding Gate or confirm Pre-8D triage (<= 3 options; free-text allowed)."},
            {"tool": "subagent:spec-research-subagent", "purpose": "Optional read-only 9-field text handoff (share_files: false, attachments_forwarded: False) for technical specs."},
        ],
        "scripts": ["case_kb_manager.py", "intake_toc_and_context.py", "slice_reader.py", "verify_fidelity.py", "stats_8d.py"],
        "refs": ["kb_index.json", "tool_routing_rules.yaml"],
        "templates": [],
        "when_to_use": "Trigger at D0 intake, on every new upload (including Case_Backup_Handoff.md or prior .xlsx rehydration), on substantive user chat turns, after > 24h pauses, before discipline gates, or when exporting QDX XML.",
        "checklist": [
            "Step 1 (Intake, Rehydration & TOC Sync): If a `*_Case_Backup_Handoff_*.md` or prior 8D `.xlsx` is uploaded, run `rehydrate_case_from_backup_or_xlsx()`. Otherwise parse 100% of uploads via `ingest_file(..., intake_dir='/mnt/data/intake')` and verify `verify_fidelity.py` (`numeric_invariants_ok` & `nav_pointers_ok`).",
            "Step 2 (Two-Pass Slicing & User-Input Ledger): Slice multi-page/multi-sheet sources via `slice_reader.py --mark-consumed` (`scan_coverage == 1.0`), tag `register_evidence(..., claim_type=...)`, track D4 `CONFIRMED_BY_TEST` / `REJECTED_BY_DATA` (`register_d4_cause`) and D3-D7 action statuses (`register_action_item`), and log turns via `log_user_input()`.",
            "Step 3 (3-Step Context Understanding Gate): Build `build_context_understanding_gate()` (3-line mirror: `Understood`, `Applicable Technical Specs`, `Open Gaps / Contradictions`) + `ask_user_question` (`<= 3` options, free-text & 'Not yet decidable' allowed; non-blocking on urgent 24h D3). Sanitize any optional `prepare_spec_research_request()` handoff (`attachments_forwarded: False`).",
            "Step 4 (Briefing & Companion Backup Handoff): Refresh `/mnt/data/case_briefing.md` via `save_master()` and emit `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` via `export_case_backup_handoff()` alongside milestones or on user request.",
        ],
        "workflow": [
            "Initialize/load `/mnt/data/cases/<case_id>/case_kb_master.json` (or `/mnt/data/case_kb_master.json`) or rehydrate seamlessly via `rehydrate_case_from_backup_or_xlsx()`.",
            "Ingest uploaded files non-destructively via `ingest_file()` + `verify_fidelity.py`, consume all `required_unit_ids` via `slice_reader.py --mark-consumed`, and seal via `mark_source_complete()`.",
            "Present the 3-line Context Mirror (`build_context_understanding_gate()`) paired with `ask_user_question` (or numbered plain-text fallback when unavailable).",
            "Maintain `register_d4_cause()` (`REVIEW | VERIFIED | CONFIRMED_BY_TEST | REJECTED_BY_DATA`) and `register_action_item()` (`PROPOSED` blocked from D6 via `project_d6_implemented_actions()`), validate `audit_case()`, and export `Case_Backup_Handoff.md`.",
        ],
        "constraints": [
            "MUST NEVER overwrite original uploads, forward binary/image attachments to `spec-research-subagent`, or mark sources `PROCESSED_100PCT` when `scan_coverage < 1.0`.",
            "MUST NEVER project `PROPOSED` actions into D6 implemented effectiveness or mark `CONFIRMED_BY_TEST` without resolvable `test_evidence_refs`.",
            "MUST NEVER write internal backup JSON markers into customer `.xlsx` sheets — keep backups strictly in separate `<case_id>_Case_Backup_Handoff_v<seq>_<sha8>.md` files.",
            "MUST preserve Human-in-the-Loop approval (`PENDING_HUMAN_REVIEW`) for formal sign-offs.",
        ],
    },
    {
        "name": "8d-initial-escalation-evaluation",
        "description": "4-Level complaint escalation evaluator (Severity 1-4 x Internal A&B 1-3 -> Level 0-4), PSCR gate & Level 3/4 9-field email draft. Do not use for 5x5 Risk v3.1.",
        "standards_mapped": ["Automotive 4-Level Escalation Matrix", "VDA PSCR", "IATF 16949:2016 (10.2.3)"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run escalation_evaluator.py against case_kb_master.json and references/escalation_rules.yaml."},
        ],
        "optional_tools": [
            {"tool": "ask_user_question", "purpose": "Collect pending internal Plant Quality A (Occurrence 1-3) or B (Detection 1-3) ratings when PROVISIONAL_MISSING_INPUTS fires."},
            {"tool": "pptx-brand-skill", "purpose": "Optional companion skill to build an executive briefing deck on Level 3 or Level 4 cases."},
        ],
        "scripts": ["escalation_evaluator.py", "case_kb_manager.py"],
        "refs": ["escalation_rules.yaml"],
        "templates": [],
        "when_to_use": "Trigger at D0 intake, after D2 defect characterization, after D3 containment/sorting updates, or whenever customer perception, failure effect, internal Poka-Yoke/detection, or product safety status changes.",
        "checklist": [
            "Compute Customer-Side `Severity = max(Customer Perception 1..4, Effect of Failure 1..4)`.",
            "Evaluate Manufacturing Plant Quality `A - Internal Occurrence (1..3)` and `B - Internal Detection (1..3)` via `matrix_ab(B, A)` -> `End-Rating Level 0..4` (or output exact `PROVISIONAL_MISSING_INPUTS` corridor `provisional_level_min..max` if A/B are pending).",
            "Output all mandatory contract fields (`Customer Perception`, `Effect of Failure`, `Severity`, `A - Internal Occurrence`, `B - Internal Detection`, `A & B`, `Escalation Level`, `Target Functions`, `Notification Channel`, `Information Requirements`).",
            "Auto-generate the 9-field English escalation email draft whenever `Escalation Level >= 3`, enforcing **`SEND EMAIL WITHOUT ATTACHMENTS` (`attachments_allowed: False`)** at `Level 4` and `PSCR` involvement on safety/liability exposure (`HUMAN_CONFIRMATION_REQUIRED`).",
        ],
        "workflow": [
            "Extract `customer_perception (1..4)`, `effect_of_failure (1..4)`, `internal_occurrence_a (1..3 | None)`, `internal_detection_b (1..3 | None)`, and `pscr_safety_flag` from verified evidence.",
            "Call `evaluate_escalation(master, inputs, pass_id='PASS_D0'|'PASS_D2'|'PASS_D3')` and `persist_escalation_and_briefing(master, result)`.",
            "Render `format_partner_escalation_markdown(result)` including the 9-field email draft for Level >= 3 (`[MISSING INPUT]` for unknowns).",
        ],
        "constraints": [
            "MUST NEVER guess missing internal `A` or `B` scores or return a finalized `Level 0` while critical inputs are unknown (`PROVISIONAL_MISSING_INPUTS`).",
            "MUST NEVER attach files or recommend attachments on a `Level 4` immediate executive alert (`attachments_allowed: False`).",
            "MUST NEVER send autonomous external/executive emails without `HUMAN_CONFIRMATION_REQUIRED`.",
        ],
    },
    {
        "name": "8d-multimodal-vision-inspector",
        "description": "Multimodal photo, microsection, GD&T & plot inspector with lossless 2x2 crops and VISUAL_OBSERVATION vs. DERIVED_HYPOTHESIS split. Do not use for Excel exports.",
        "standards_mapped": ["VDA Field Failure Analysis", "AIAG CQI-20", "OWASP LLM01:2026"],
        "required_tools": [
            {"tool": "vision", "purpose": "Inspect defect images, microsections, schematics, and crops visually."},
            {"tool": "execute_code", "purpose": "Run image_prep.py and vision_evidence_ingestor.py to persist validated findings."},
        ],
        "optional_tools": [
            {"tool": "artifacts", "purpose": "Render extracted schematic/escape-point Mermaid diagrams interactively."},
        ],
        "scripts": ["image_prep.py", "vision_evidence_ingestor.py", "case_kb_manager.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger whenever the user uploads damage photos, metallography cross-sections, engineering drawings (GD&T), process schematics, or measurement plots.",
        "checklist": [
            "Classify modality (`DAMAGE_PHOTO`, `METALLOGRAPHY_MICROSECTION`, `TECH_DRAWING_GDT`, `SCHEMATIC_PROCESS_FLOW`, `MEASUREMENT_PLOT`).",
            "Generate lossless 2x2 quadrant crops via `image_prep.py` for dense drawings or PDF pages instead of guessing small text.",
            "Mark illegible regions strictly as `[UNREADABLE - MANUAL INSPECTION REQUIRED]`.",
            "Separate objective `VISUAL_OBSERVATION` (`VERIFIED`) from causal `DERIVED_HYPOTHESIS` (`HYPOTHESIS` + `derived_from_ev_ids` + `verification_required`).",
        ],
        "workflow": [
            "Register visual artifact in manifest via `register_visual_source(master, path)`.",
            "For high-resolution files, create lossless quadrant crops using `generate_lossless_quadrant_crops()` or `render_pdf_page_and_crop()`.",
            "Persist objective observations via `add_vision_evidence(..., evidence_kind='VISUAL_OBSERVATION')`.",
            "Persist testable hypotheses linked via `derived_from_ev_ids`; render schematic graphs with `render_diagram_graph_mermaid()`.",
        ],
        "constraints": [
            "MUST NEVER alter or regeneratively edit original engineering photos or drawings.",
            "MUST NEVER store `DERIVED_HYPOTHESIS` with status `VERIFIED`.",
            "MUST NEVER include speculative causal assertions inside `VISUAL_OBSERVATION`.",
        ],
    },
    {
        "name": "8d-rca-ishikawa-5why",
        "description": "D4 6M Ishikawa, KT IS/IS-NOT, RCO/RCE 5-Why reverse logic, FB Y/N/? check, 15m Gemba tests & native Fishbone PNG fallback. Do not use for SPC or Excel exports.",
        "standards_mapped": ["IATF 16949:2016 (10.2.3)", "AIAG CQI-20", "VDA Volume 8D"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run rca_validator.py and mermaid_8d.py for deterministic RCA, FB Y/N/? mapping, 15-min co-creation, and native Fishbone PNGs."},
        ],
        "optional_tools": [
            {"tool": "artifacts", "purpose": "Render validated Ishikawa 6M + 5-Why Hybrid or FTA Mermaid diagrams."},
            {"tool": "rethink-context", "purpose": "Optional companion skill ONLY on D4 dead-ends or Frame-Lock suspicion."},
        ],
        "scripts": ["mermaid_8d.py", "rca_validator.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger during D2 IS/IS-NOT structuring and D4 root cause modeling to co-create 15-min shopfloor exclusion tests, validate 6M + RCO/RCE/Systemic 5-Why chains, map Fishbone Y/N/? checks, and render Mermaid or `< 800 KiB` native PNG diagrams.",
        "checklist": [
            "Co-create 2-3 contrasting physical/systemic hypotheses paired with concrete 15-minute shopfloor exclusion tests (`build_d4_cocreation_hypotheses()`), preserving ruled-out paths as `REJECTED_BY_DATA`.",
            "Verify 6M coverage (`>= 2` LOW/NONE -> Gap Alert), KT IS/IS-NOT distinctions, strictly separate Occurrence (RCO) & Non-Detection/Escape (RCE) chains, and Escape-Point Control Plan / test-step binding (`validate_escape_point_cp_binding()`).",
            "Map Fishbone check strictly via `map_cause_to_fb_check()`: `Y` ONLY on `CONFIRMED_BY_TEST` with valid `test_evidence_refs`, `N` on `REJECTED_BY_DATA`, `?` otherwise (`build_verbal_test_partner_bridge()` when a QE reports a verbal trial without a PDF yet).",
            "Render `render_ishikawa_5why_hybrid()` (`<= 44`-char labels) and auto-generate `< 800 KiB` `_v01_<sha8>.png` via `render_fishbone_with_local_fallback()` for Sheet-2 Excel embedding.",
        ],
        "workflow": [
            "Solicit the QE's Gemba observation and generate 2-3 contrasting D4 hypotheses + 15-min shopfloor exclusion tests via `build_d4_cocreation_hypotheses()`.",
            "Run `validate_rca_package(ishikawa_6m, rco_chain, rce_chain, kt_rows)` and `validate_escape_point_cp_binding(escape_text)`.",
            "Map branch statuses with `map_cause_to_fb_check()` (using `build_verbal_test_partner_bridge()` for verbal trials) and render Mermaid + local `< 800 KiB` Matplotlib Fishbone PNG via `render_fishbone_with_local_fallback()`.",
        ],
        "constraints": [
            "MUST NEVER merge RCO and RCE into one generic 5-Why chain or output `FB = 'Y'` without empirical `CONFIRMED_BY_TEST` + `test_evidence_refs`.",
            "MUST NEVER stop a 5-Why chain below depth 3 or treat operator error as a root cause without systemic cause.",
        ],
    },
    {
        "name": "8d-stats-and-msa",
        "description": "Minitab-equivalent 14-dist ID, 3P guard, Rule-1 Sixpack, 2026 SPC (.G/.Z/Cwk), Crossed ANOVA Gage R&R, VDA 5 & c=0 plans. Do not use for qualitative 5-Why text.",
        "standards_mapped": ["AIAG-VDA SPC (July 2026)", "ISO 22514-2 / 22514-7", "VDA Volume 5 (2021)", "AIAG MSA 4th Ed."],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Execute stats_8d.py, spc_minitab_engine.py, capability_sixpack_plot.py, msa_anova.py, and spc_msa_interpreter.py in /mnt/data."},
        ],
        "optional_tools": [
            {"tool": "calculator", "purpose": "Use Calculator instead of Python for trivial L1 PPM (denominator > 0), scrap %, or day-delta arithmetic."},
            {"tool": "wolfram", "purpose": "Independent cross-check of symbolic distributions using strictly anonymized numeric inputs."},
        ],
        "scripts": ["stats_8d.py", "spc_minitab_engine.py", "capability_sixpack_plot.py", "msa_anova.py", "spc_msa_interpreter.py"],
        "refs": ["capability_sixpack_interpretation_kb.md", "msa_and_gage_rr_interpretation_kb.md"],
        "templates": [],
        "when_to_use": "Trigger during D2 measurement validation (Type 1 Cg/Cgk, Crossed 2-Way ANOVA Gage R&R, VDA 5 Q_MS/Q_MP, Kappa), D4 Good-vs-Bad / 14-distribution ID / Capability Sixpack analysis, or D6 effectiveness and c=0 sampling proof.",
        "checklist": [
            "Validate measurement capability (`msa_gage_rr_anova` with `alpha=0.25` pooling & `xbar_pct_outside_limits >= 50%` anti-trap, `msa_type1_cg_cgk`, `vda5_uncertainty_budget`, or `cohens_kappa` / `fleiss_kappa`) BEFORE interpreting process capability.",
            "Run `identify_distributions_14()` (3P boundary degeneracy guard -> automatic 2P/Johnson fallback) and `capability_sixpack_analysis(..., alarm_profile='standard_rule1')` (`ddof=1`, Rules 2-8 as non-blocking `diagnostic_hints[]` against alert fatigue).",
            "Interpret via `interpret_capability_sixpack()` (`references/capability_sixpack_interpretation_kb.md`), reporting classical `Cp/Cpk`/`Pp/Ppk` alongside `aiag_vda_2026_view` (`.G` ISO 22514-2 vs. `.Z` Z-score + `Cwk`), and export `< 800 KiB` `_v01_<sha8>.png` Sixpack plots.",
            "Verify D6 zero-defect sample plans via `c0_sample_size_binomial` or `c0_sample_size_hypergeometric` and guard rates with `compute_verified_rate_or_ppm()` (`denominator <= 0 -> MISSING`).",
        ],
        "workflow": [
            "Load validated dataset from `/mnt/data` (zero runtime `pip install`; pure `numpy`/`scipy`/`pandas`/`matplotlib`).",
            "Execute `msa_gage_rr_anova()` + `interpret_gage_rr()` or `capability_sixpack_analysis()` + `plot_capability_sixpack()` + `interpret_capability_sixpack()`.",
            "Persist rounded metrics and `< 800 KiB` collision-free `_v01_<sha8>.png` chart paths into `case_kb_master.json` for Sheet-2 Excel embedding.",
        ],
        "constraints": [
            "MUST NEVER estimate p-values, Cpk/Ppk/Cwk, Gage R&R, or c=0 sample sizes mentally (Zero-LLM-Math) or use `ddof=0` on sample standard deviations.",
            "MUST NEVER report normal `Cp/Cpk` on untransformed non-normal distributions or misread an MSA Xbar chart with points outside limits as 'out of control'.",
            "MUST NEVER transmit part numbers, customer names, or raw confidential CSVs to Wolfram.",
        ],
    },
    {
        "name": "8d-fmea-cp-ppf-advisor",
        "description": "AIAG-VDA 2019 FMEA Action Priority (H/M/L, never RPN), Control Plan 2024 readiness (Poka-Yoke, Red-Rabbit) & VDA 2 PPA triggers. Do not use for SPC or Gage R&R.",
        "standards_mapped": ["AIAG-VDA FMEA (2019)", "AIAG Control Plan (1st Ed. 2024)", "VDA Volume 2 PPA (7th Ed. 2026)", "IEC 82079-1 SAFE"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run fmea_ap_engine.py deterministically for AP lookup, CP 2024 readiness, and PPA triggers."},
        ],
        "optional_tools": [
            {"tool": "file_search", "purpose": "Consult flat KB docs 27_aiag_cqi_18_error_proofing_reference.md and 28_vda_6_3_2023_and_core_tools_2024_2026_reference.md."},
        ],
        "scripts": ["fmea_ap_engine.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger during D3 rework risk assessment, D4 FMEA reverse-check, D5 Poka-Yoke/PPA planning, and D7 PFMEA + Control Plan 2024 closure.",
        "checklist": [
            "Compute Action Priority (`H`/`M`/`L`) via `calculate_action_priority(s, o, d)` — NEVER compute legacy RPN.",
            "Verify Control Plan 2024 rows include Poka-Yoke verification, Red-Rabbit frequency, Safe Launch, and reaction plan.",
            "Check VDA Volume 2 PPA / AIAG PPAP triggers via `check_vda2_ppa_triggers()` for any D5 change.",
            "Mark PPA/PPAP notification decisions `PENDING_HUMAN_REVIEW`.",
        ],
        "workflow": [
            "Evaluate pre- and post-PCA (S, O, D) rankings with `calculate_action_priority()`.",
            "Run `check_control_plan_2024_readiness()` on proposed D7 Control Plan updates.",
            "Run `check_vda2_ppa_triggers()` on proposed D5 process/material/tooling modifications.",
        ],
        "constraints": [
            "MUST NEVER compute, cite, or rank risks using obsolete RPN (`S x O x D`).",
            "MUST NEVER substitute retraining alone for CQI-18 Poka-Yoke controls when AP = H.",
        ],
    },
    {
        "name": "8d-report-auditor-and-scorer",
        "description": "12-column VDA Volume 8D report auditor (Basic OK/NOK + Excellence %), D6 PROPOSED lock, clean-point/CP checks & SQE triggers. Do not use for customer prose edits.",
        "standards_mapped": ["VDA Volume 8D (2018)", "IATF 16949 SI 20", "Customer SQE Portal Criteria"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run audit_8d_report.py against references/vda_8d_assessment_rubric.json."},
        ],
        "optional_tools": [
            {"tool": "artifacts", "purpose": "Render clean 12-column audit scorecard Markdown artifact."},
            {"tool": "docx-brand-skill", "purpose": "Optional companion skill for formal supplier 8D evaluation or rejection documents."},
        ],
        "scripts": ["audit_8d_report.py", "case_kb_manager.py"],
        "refs": ["vda_8d_assessment_rubric.json"],
        "templates": [],
        "when_to_use": "Trigger when reviewing an incoming supplier 8D report for acceptance/rejection OR before submitting an authored 8D report to a customer portal.",
        "checklist": [
            "Score all 12 VDA 8D columns (`General`, `D1`..`D8`) for Basic (`OK`/`NOK`, `1 NOK = overall NOK`) and Excellence (`0-100%`).",
            "Verify physical D3 Clean-Point part/label marking (`d3_clean_point_marking`), D4 Escape-Point Control Plan / test-step reference (`d4_escape_cp_reference`), and D7 FMEA revision + Read-Across (`d7_fmea_revision`, `d7_read_across_done`).",
            "Enforce `D6_PROPOSED_ACTION_LOCK`: reject any `PROPOSED` action listed inside D6 implemented effectiveness (`D6_O`/`D6_N` -> `NOK`).",
            "Surface all triggered SQE rejection points and recommend fresh-context VDA 6.3 review on critical submissions.",
        ],
        "workflow": [
            "Parse supplier or active case payload into structured discipline dictionary.",
            "Run `score_8d_report(report)` using `vda_8d_assessment_rubric.json`.",
            "If `overall_basic == 'NOK'`, output evidence gaps and constructive `supplier_rejection_draft` for human review.",
        ],
        "constraints": [
            "MUST NEVER pass an 8D report as Overall Basic `OK` if any single discipline column is `NOK` or if `PROPOSED` actions appear in D6.",
            "MUST maintain legally neutral, evidence-based tone without accusing individuals.",
        ],
    },
    {
        "name": "8d-vda63-process-auditor",
        "description": "VDA 6.3:2023 P6 & P7 process auditor scoring {0,4,6,8,10} with (*) and <70%/<80% downgrades plus 150-250w Frame-Lock challenge. Do not use for Excel template export.",
        "standards_mapped": ["VDA 6.3:2023 (P6/P7)", "IATF 16949:2016", "VDA Volume 20 AIQM"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run vda63_scorer.py deterministically on P6/P7 question evaluations."},
        ],
        "optional_tools": [
            {"tool": "artifacts", "purpose": "Display P6/P7 audit scorecard and Frame-Lock challenge brief."},
        ],
        "scripts": ["vda63_scorer.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger before closing critical customer 8D reports (Pre-D3/D5/D8), on repeat defects, on Level 3/4 escalations, or when conducting VDA 6.3 P6/P7 process verification.",
        "checklist": [
            "Accept only `{0, 4, 6, 8, 10}` question scores (`None` for non-applicable).",
            "Enforce automatic downgrade to `B` on any `(*)` score=4, non-`(*)` score=0, or element `[70%, 80%)`.",
            "Enforce automatic downgrade to `C` on any `(*)` score=0 or element `< 70%`.",
            "Generate 150-250 word Frame-Lock steelman challenge before final customer submission.",
        ],
        "workflow": [
            "Evaluate relevant P6 (Manufacturing) and P7 (Customer Care) audit questions with objective evidence.",
            "Invoke `score_vda63_audit(questions)` and review any `downgrade_reasons`.",
            "Invoke `generate_frame_lock_counter_argument()` and advise an independent fresh-chat audit review on critical claims.",
        ],
        "constraints": [
            "MUST NEVER override automatic VDA 6.3 (*) or element-threshold downgrades.",
            "MUST keep formal audit grading decisions strictly under human authority (`PENDING_HUMAN_REVIEW`).",
        ],
    },
    {
        "name": "8d-customer-wording-and-audit-shield",
        "description": "Loyal SQE wording ghostwriter: strips rejection & AI-cliche triggers, reframes systemically, drafts Clock-1 interims & soft-nudges refs. Do not use for SPC math.",
        "standards_mapped": ["VDA Volume 8D (2018)", "IATF 16949:2016 (10.2.3/10.2.4)", "Strict Customer 8D Portal Standards"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run wording_audit_shield.py against references/customer_wording_and_rejection_rules.yaml and case_kb_master.json."},
        ],
        "optional_tools": [
            {"tool": "docx-brand-skill", "purpose": "Optional companion skill for formal customer letters or third-party inspection statements."},
        ],
        "scripts": ["wording_audit_shield.py"],
        "refs": ["customer_wording_and_rejection_rules.yaml"],
        "templates": [],
        "when_to_use": "Trigger when drafting or polishing Clock-1 interim 8D portal responses, final customer 8D text, third-party inspection replies, or NTF statements to shield the Quality Engineer from SQE wording rejections.",
        "checklist": [
            "Scan draft text via `scan_customer_draft(draft_text, case_kb=master, discipline=..., user_provided_refs=...)` for customer SQE rejection triggers (human-error D4, future-tense D3, standalone retraining D5, `'sporadic'`/`'isolated'`, liability admissions) and AI-chatbot filler.",
            "Preserve QE-supplied document references (`user_provided_refs`, e.g., `'Annex 3'`) without blocking — surface only a friendly `SOFT_NUDGE_UNLINKED_REF` hint; reserve `BLOCKED_UNVERIFIED_CLAIM` strictly for AI-invented references or fabricated metrics.",
            "Apply honesty-bound systemic reframing (tagging unconfirmed mechanisms `[HYPOTHESIS]`) and use `build_clock1_interim_frame(master)` for urgent Clock-1 interim updates citing real `REJECTED_BY_DATA` ruled-out paths.",
            "Keep partner feedback 100% free of policing words (`FORBIDDEN`, `ILLEGAL`, `VIOLATION`).",
        ],
        "workflow": [
            "Collect the QE's draft notes (plus any explicit `user_provided_refs`) or active `case_kb_master.json`.",
            "Run `scan_customer_draft()` (or `build_clock1_interim_frame()` on tight Clock-1 customer SLAs).",
            "Deliver the clean, audit-ready Engineering English rewrite immediately alongside any `SOFT_NUDGE_UNLINKED_REF` tip.",
        ],
        "constraints": [
            "MUST NEVER invent machine/gauge/CP/FMEA IDs, lower FMEA Action Priority without a real technical measure, or extrapolate short-term capability as long-term validation.",
            "MUST NEVER block or reprimand the Quality Engineer for citing their own valid external annex/reference (`SOFT_NUDGE_UNLINKED_REF` only).",
        ],
    },
    {
        "name": "8d-vda-aiag-excel-suite",
        "description": "Pure 2-sheet English VDA/AIAG .xlsx exporter (8D + >900c Sheet-2 overflow, 5-Why, 6M, Alert) + companion Case_Backup_Handoff.md. Do not use for 5x5 Risk v3.1.",
        "standards_mapped": ["VDA Volume 8D (2018)", "AIAG CQI-20", "OOXML Integrity Standard"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run export_8d_suite.py in /mnt/data to build pure 2-sheet Excel reports and companion Case_Backup_Handoff.md."},
        ],
        "optional_tools": [
            {"tool": "ask_user_question", "purpose": "Confirm deliverable format (Excel vs. PPTX/DOCX) when ambiguous."},
        ],
        "scripts": ["export_8d_suite.py", "case_kb_manager.py"],
        "refs": ["template_registry.json"],
        "templates": [
            "VDA_AIAG_8D_Report_Template_EN.xlsx",
            "AIAG_VDA_5Why_3Legged_Template_EN.xlsx",
            "VDA_AIAG_Ishikawa_6M_Template_EN.xlsx",
            "VDA_AIAG_Quality_Alert_Template_EN.xlsx",
        ],
        "when_to_use": "Trigger when the user requests official 8D, 3-Legged 5-Why, 6M Ishikawa, or Quality Alert `.xlsx` exports.",
        "checklist": [
            "Verify Sheet-1 dynamic anchor integrity (`verify_8d_anchor_integrity`), block any `PROPOSED` actions from D6 export, and neutralize formula-injection prefixes (`= + - @ \\t \\r`).",
            "Route texts `> 900` characters via evidence-preserving `display_value` on Sheet 1 (`8D Report`) + 100% unabridged `OVERFLOW_FULL_TEXT` block on Sheet 2 (`Attachments`), and scale all `< 800 KiB` PNG charts/photos onto Sheet 2 without overlap.",
            "Keep Sheet 1 & Sheet 2 100% customer-pure (`verify_export_contract()['customer_excel_pure'] == True` and `verify_xlsx()['status'] == 'PACKAGE_CHECK_PASSED'`).",
            "Automatically emit the separate companion `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` alongside `8d_en` exports for instant session recovery or cross-agent handoff.",
        ],
        "workflow": [
            "Map active case fields from `case_kb_master.json` into template keys (`lang='en'`).",
            "Call `export_report(template_key, data, out_path, lang='en', attachments=..., case_kb=master, unique_output_name=True)`.",
            "Verify `verify_export_contract(actual_xlsx_path)` and provide both the customer-pure `.xlsx` download link and the internal `Case_Backup_Handoff.md` file.",
        ],
        "constraints": [
            "MUST NEVER embed photos, plots, or internal `CASE_STATE_JSON` backup markers inside customer `.xlsx` sheets.",
            "MUST NEVER overwrite source templates in `references/templates/` or export `PROPOSED` actions as completed D6 items.",
            "MUST NEVER accept non-English export language codes in this open-source suite (`ValueError`).",
        ],
    },
    {
        "name": "automotive-risk-assessment-v3",
        "description": "4-module Automotive Risk Assessment v3.1 (5x5 without N0 lock, FMEA_ORDINAL_ONLY guard, disjoint balance, 95% Wilson cap, PSCR). Do not use for 4-level D0 rating.",
        "standards_mapped": ["ISO 31000", "VDA PSCR", "AIAG-VDA FMEA 2019"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Execute risk_excel_generator_v3_1.py / run_risk_agent.py and verify_xlsx()."},
        ],
        "optional_tools": [
            {"tool": "ask_user_question", "purpose": "Clarify whether People / Legal-Compliance exposure triggers PSCR escalation review."},
        ],
        "scripts": ["risk_excel_generator_v3_1.py", "run_risk_agent.py"],
        "refs": ["risk_input_schema_v3.json", "template_registry.json"],
        "templates": ["Automotive_Risk_Assessment_Template_EN.xlsx"],
        "when_to_use": "Trigger during D0/D3/D5 when formal qualitative 5x5 risk scoring, probability chain projection, containment balance verification, Wilson detection capping, or PSCR escalation gating is needed.",
        "checklist": [
            "Keep Modules 1 (5x5) & 2 (Probability) active even when `quantity=None` and `n0=None`.",
            "Strictly separate `case.quantity`, `chain.reference_quantity`, and `case.n0` (`null` stays `null`, never default to `0`).",
            "Reject `FMEA_ORDINAL_ONLY` inside Module 2 probability chains and reject `accounted > n0` in Module 3.",
            "Verify `verify_xlsx() == PACKAGE_CHECK_PASSED` and preserve `PENDING_HUMAN_REVIEW` / `NOT_PERFORMED` on Module 4.",
        ],
        "workflow": [
            "Build schema v2.0 JSON payload citing verified `source_ids`.",
            "Run `run_risk_agent.py --input payload.json --output-dir /mnt/data/` (or `evaluate_and_export()`).",
            "If repairing/re-exporting an existing workbook, use `--reexport-xlsx <in.xlsx> --reexport-output <out.xlsx>`.",
        ],
        "constraints": [
            "MUST NEVER multiply ordinal FMEA S/O/D scores (1-10) as probabilities.",
            "MUST NEVER issue automated release (`NOT_PERFORMED`) or recall (`NOT_PERFORMED`) decisions.",
            "MUST escalate to PSCR review (`YES`) whenever `People` or `Legal-Compliance` reaches `HIGH` or `VERY_HIGH`.",
        ],
    },
]


def _validate_agentskills_spec(name: str, description: str, body: str) -> None:
    if not (1 <= len(name) <= 64) or not SKILL_NAME_RE.match(name):
        raise ValueError(f"Invalid agentskills.io skill name {name!r}")
    if "claude" in name or "anthropic" in name:
        raise ValueError(f"Skill name {name!r} must never contain 'claude' or 'anthropic'")
    if len(description) > 200:
        raise ValueError(f"Skill {name!r} description length {len(description)} exceeds 200-char agentskills.io limit")
    if "do not use for" not in description.lower():
        raise ValueError(f"Skill {name!r} description missing 'Do not use for...' exclusion trigger")
    line_count = len(body.splitlines())
    if line_count > 500:
        raise ValueError(f"Skill {name!r} SKILL.md body {line_count} lines exceeds 500-line agentskills.io limit")


def _render_quick_reference_md(spec: dict[str, Any]) -> str:
    scripts_md = "\n".join(f"- `scripts/{s}`" for s in spec["scripts"]) or "- *(No bundled scripts)*"
    refs_md = "\n".join(f"- `references/{r}`" for r in ["quick_reference.md", *spec["refs"]])
    tpl_md = "\n".join(f"- `references/templates/{t}`" for t in spec["templates"])
    if tpl_md:
        refs_md = f"{refs_md}\n{tpl_md}"
    standards_md = ", ".join(spec["standards_mapped"])
    return (
        f"# Quick Reference - `{spec['name']}` (v{SKILL_VERSION})\n\n"
        f"- **Author:** `{AUTHOR}` | **License:** `{LICENSE}` | **Standard:** `agentskills.io`\n"
        f"- **Normative Scope:** {standards_md}\n"
        f"- **Summary:** {spec['description']}\n\n"
        f"## Bundled Scripts\n{scripts_md}\n\n"
        f"## Bundled References & Templates\n{refs_md}\n"
    )


def _render_skill_md(spec: dict[str, Any]) -> str:
    fm = {
        "name": spec["name"],
        "version": SKILL_VERSION,
        "author": AUTHOR,
        "license": LICENSE,
        "description": spec["description"],
        "min_librechat_version": MIN_LIBRECHAT_VERSION,
        "recommended_librechat_version": REC_LIBRECHAT_VERSION,
        "librechat_features_required": FEATURES_CODE,
        "tools_in_context": {
            "required": spec["required_tools"],
            "optional": spec["optional_tools"],
        },
        "standards_mapped": spec["standards_mapped"],
    }
    yaml_block = yaml.safe_dump(fm, sort_keys=False, allow_unicode=False).strip()

    req_rows = "\n".join(
        f"| `{t['tool']}` | Required | {t['purpose']} |" for t in spec["required_tools"]
    )
    opt_rows = "\n".join(
        f"| `{t['tool']}` | Optional | {t['purpose']} |" for t in spec["optional_tools"]
    )
    checklist_md = "\n".join(f"- [ ] {item}" for item in spec["checklist"])
    workflow_md = "\n".join(f"{idx}. {step}" for idx, step in enumerate(spec["workflow"], start=1))
    constraints_md = "\n".join(
        f"- **{c.split(' ', 1)[0]}** {c.split(' ', 1)[1]}" if " " in c else f"- {c}" for c in spec["constraints"]
    )

    body = (
        f"# Skill: {spec['name']}\n\n"
        f"## Runtime & Tool Context\n"
        f"- **Author:** `{AUTHOR}` | **License:** `{LICENSE}` | **Version:** `{SKILL_VERSION}`\n"
        f"- **Platform Standard:** `agentskills.io` (LibreChat `{MIN_LIBRECHAT_VERSION}+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)\n"
        f"- **Standards Mapped:** {', '.join(spec['standards_mapped'])}\n\n"
        f"| Tool / Companion | Requirement | Role in Skill |\n"
        f"| :--- | :--- | :--- |\n"
        f"{req_rows}\n"
        f"{opt_rows}\n\n"
        f"## When to Use\n{spec['when_to_use']}\n\n"
        f"## Required Execution Checklist\n{checklist_md}\n\n"
        f"## Workflow\n{workflow_md}\n\n"
        f"## Hard Constraints\n{constraints_md}\n"
    )
    _validate_agentskills_spec(spec["name"], spec["description"], body)
    return f"---\n{yaml_block}\n---\n\n{body}"


def _render_all_in_one_skill_md() -> str:
    aio_name = "blame-the-process-all-in-one"
    aio_desc = (
        "All-in-one 8D & Risk v3.1 bundle: 100% intake, 4-level escalation, vision, Minitab SPC/MSA, "
        "RCA, audits, SQE shield & pure .xlsx. Do not use for external web scrapes."
    )
    fm = {
        "name": aio_name,
        "version": SKILL_VERSION,
        "author": AUTHOR,
        "license": LICENSE,
        "description": aio_desc,
        "min_librechat_version": MIN_LIBRECHAT_VERSION,
        "recommended_librechat_version": REC_LIBRECHAT_VERSION,
        "librechat_features_required": FEATURES_CODE,
        "tools_in_context": {
            "required": [
                {"tool": "execute_code", "purpose": "Run all 22 deterministic Python scripts inside /mnt/data Stateful Conversation Workspace."},
            ],
            "optional": [
                {"tool": "vision", "purpose": "Analyze uploaded photos, microsections, drawings, schematics, and plots."},
                {"tool": "calculator", "purpose": "L1 PPM (denominator > 0), scrap %, and D3 quick balance arithmetic."},
                {"tool": "wolfram", "purpose": "Anonymized symbolic statistics and physics unit checks."},
                {"tool": "file_search", "purpose": "Query flat 24-file KB via references/kb_index.json (never query active uploads)."},
                {"tool": "web_search", "purpose": "Anonymized lookup of public IATF SIs, CSR updates, or regulatory recalls."},
                {"tool": "ask_user_question", "purpose": "3-Step Context Understanding Gate and sparse 1-click choices (<= 3 options)."},
                {"tool": "artifacts", "purpose": "Render interactive Mermaid diagrams, briefings, and scorecards (sharing off by default)."},
            ],
        },
        "standards_mapped": [
            "IATF 16949:2016+SI20",
            "VDA Volume 8D / 4 / 5 / 6.3:2023 / 2 (2026) / 7 QDX / 20 AIQM",
            "AIAG CQI-20 / CQI-18 / Control Plan 2024 / AIAG-VDA SPC 2026 / FMEA 2019",
            "ISO 22514-2 / ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026",
        ],
    }
    yaml_block = yaml.safe_dump(fm, sort_keys=False, allow_unicode=False).strip()
    skills_list = "\n".join(f"- **{s['name']}:** {s['description']}" for s in SKILL_SPECS)

    body = (
        f"# Blame the Process - All-in-One Automotive 8D & Risk Skill\n\n"
        f"## Runtime & Tool Context\n"
        f"- **Author:** `{AUTHOR}` | **License:** `{LICENSE}` | **Version:** `{SKILL_VERSION}`\n"
        f"- **LibreChat Compatibility:** Minimum `{MIN_LIBRECHAT_VERSION}` | Recommended `{REC_LIBRECHAT_VERSION}`\n"
        f"- **Deployment Mode:** Single-slot fallback bundle combining all 11 modular skills and 22 Python engines (prefer the 11 individual ZIPs for maximum Progressive Disclosure efficiency).\n\n"
        f"## Bundled Capabilities\n{skills_list}\n\n"
        f"## Required Execution Checklist\n"
        f"- [ ] Maintain `/mnt/data/cases/<case_id>/case_kb_master.json` as Single Source of Truth with SHA-256, 100% TOC/Fidelity/Ledger verification, and separate `Case_Backup_Handoff.md`.\n"
        f"- [ ] Enforce Zero-LLM-Math (`Calculator`, `Wolfram`, `stats_8d.py`, `spc_minitab_engine.py`, `msa_anova.py`, `risk_excel_generator_v3_1.py`).\n"
        f"- [ ] Enforce 100% customer-pure 2-sheet English `.xlsx` exports via `verify_export_contract()` and `verify_xlsx() == PACKAGE_CHECK_PASSED`.\n"
        f"- [ ] Keep all release, PPA, escalation, and D8 decisions strictly `PENDING_HUMAN_REVIEW` / `HUMAN_CONFIRMATION_REQUIRED`.\n\n"
        f"## Hard Constraints\n"
        f"- **MUST** reject operator/human error alone without systemic cause (Process before People).\n"
        f"- **MUST NEVER** query active uploaded files solely through File Search or execute runtime pip installs.\n"
    )
    _validate_agentskills_spec(aio_name, aio_desc, body)
    return f"---\n{yaml_block}\n---\n\n{body}"


def is_clean_archive_path(file_path: Path) -> bool:
    if file_path.is_symlink():
        raise ValueError(f"Symlink forbidden in agentskills.io package: {file_path}")
    if any(part in EXCLUDED_PARTS for part in file_path.parts):
        return False
    if file_path.name in EXCLUDED_FILE_NAMES or file_path.name.startswith("._"):
        return False
    if file_path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    return True


def zip_directory_clean(src_dir: Path, zip_path: Path, arc_prefix: str) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(src_dir.rglob("*")):
            if file_path.is_symlink():
                raise ValueError(f"Symlink forbidden in agentskills.io package: {file_path}")
            if file_path.is_file() and is_clean_archive_path(file_path):
                rel = file_path.relative_to(src_dir)
                zf.write(file_path, arcname=(Path(arc_prefix) / rel).as_posix())


def build_all() -> None:
    if not DIST_LICENSE.is_file():
        raise FileNotFoundError(f"Missing {DIST_LICENSE}")

    if SKILLS_OUT.exists():
        shutil.rmtree(SKILLS_OUT)
    SKILLS_OUT.mkdir(parents=True, exist_ok=True)

    for stale_zip in SKILLS_BASE.glob("*.zip"):
        stale_zip.unlink()

    (SKILLS_BASE / "SKILL.md").write_text(_render_all_in_one_skill_md(), encoding="utf-8")

    for spec in SKILL_SPECS:
        name = spec["name"]
        sdir = SKILLS_OUT / name
        sdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(DIST_LICENSE, sdir / "LICENSE")
        (sdir / "SKILL.md").write_text(_render_skill_md(spec), encoding="utf-8")

        if spec["scripts"]:
            (sdir / "scripts").mkdir(parents=True, exist_ok=True)
            for script_name in spec["scripts"]:
                shutil.copy2(SCRIPTS_SRC / script_name, sdir / "scripts" / script_name)

        # Guarantee every agentskills.io skill has a clean references/ folder
        (sdir / "references").mkdir(parents=True, exist_ok=True)
        (sdir / "references" / "quick_reference.md").write_text(_render_quick_reference_md(spec), encoding="utf-8")

        for ref_name in spec["refs"]:
            if ref_name == "template_registry.json":
                reg = json.loads((REFS_SRC / ref_name).read_text(encoding="utf-8"))
                reg["templates"] = {
                    k: v
                    for k, v in reg.get("templates", {}).items()
                    if v.get("assigned_skill") == name
                }
                (sdir / "references" / ref_name).write_text(
                    json.dumps(reg, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
                )
            else:
                shutil.copy2(REFS_SRC / ref_name, sdir / "references" / ref_name)

        if spec["templates"]:
            (sdir / "references" / "templates").mkdir(parents=True, exist_ok=True)
            for tpl_name in spec["templates"]:
                shutil.copy2(TEMPLATES_SRC / tpl_name, sdir / "references" / "templates" / tpl_name)

        zip_path = SKILLS_BASE / f"{name}.zip"
        zip_directory_clean(sdir, zip_path, arc_prefix=name)

    aio_zip = SKILLS_BASE / "blame-the-process-all-in-one-skill.zip"
    if aio_zip.exists():
        aio_zip.unlink()
    with zipfile.ZipFile(aio_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        root_prefix = Path("blame-the-process-all-in-one")
        zf.write(SKILLS_BASE / "SKILL.md", arcname=(root_prefix / "SKILL.md").as_posix())
        zf.write(DIST_LICENSE, arcname=(root_prefix / "LICENSE").as_posix())
        for folder in (SCRIPTS_SRC, REFS_SRC):
            for fpath in sorted(folder.rglob("*")):
                if fpath.is_file() and is_clean_archive_path(fpath):
                    rel = fpath.relative_to(SKILLS_BASE)
                    zf.write(fpath, arcname=(root_prefix / rel).as_posix())

    total_desc_chars = sum(len(s["description"]) for s in SKILL_SPECS)
    max_desc_chars = max(len(s["description"]) for s in SKILL_SPECS)
    print(
        f"Packaged {len(SKILL_SPECS)} agentskills.io modular ZIPs + 1 All-in-One ZIP "
        f"(max_desc={max_desc_chars} <= 200, total_desc={total_desc_chars} <= 2200) under {SKILLS_BASE}"
    )


if __name__ == "__main__":
    build_all()
    validator = SCRIPTS_SRC / "validate_skill_bundle.py"
    proc = subprocess.run([sys.executable, str(validator)], check=True)
    raise SystemExit(proc.returncode)

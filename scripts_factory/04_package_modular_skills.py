#!/usr/bin/env python3
"""Generate agentskills.io-compliant SKILL.md manifests, assemble all 10 modular skills, pack 10 + 1 ZIPs, and validate.

Enforces the strict cross-platform agentskills.io intersection (LibreChat, Google Gemini Skills,
OpenAI ChatGPT Skills/Plugins & Codex CLI, Anthropic Claude Custom Skills & Claude Code, Open WebUI >= v0.12.0):
- `name`: 1-64 chars, `^[a-z0-9]+(-[a-z0-9]+)*$`, matches folder name, never contains "claude" or "anthropic".
- `description`: strictly `<= 200` characters with primary semantic triggers in the first 90 characters.
- `SKILL.md`: body `<= 500` lines, clean `scripts/` and `references/` in every skill, zero hidden/compiled files or symlinks.

Author: David Oertel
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

AUTHOR = "David Oertel"
LICENSE = "MIT"
SKILL_VERSION = "1.2.0"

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
        "description": "8D case state, 100% TOC/file/user-input intake & quality gates in /mnt/data/case_kb_master.json; Two-Pass Nav-Maps, numeric fidelity, 30s briefings, 6M blindspots, and QDX XML.",
        "standards_mapped": ["IATF 16949:2016 (10.2.3)", "VDA Volume 8D (2018)", "VDA Volume 7 QDX", "OWASP LLM01:2026"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run case_kb_manager.py, intake_toc_and_context.py, slice_reader.py, and verify_fidelity.py in /mnt/data."},
        ],
        "optional_tools": [
            {"tool": "file_search", "purpose": "Resolve standards references using references/kb_index.json (never query active uploads via File Search)."},
            {"tool": "ask_user_question", "purpose": "Confirm Pre-8D container choice or resolve open hard-stop blockers (<= 3 options)."},
        ],
        "scripts": ["case_kb_manager.py", "intake_toc_and_context.py", "slice_reader.py", "verify_fidelity.py"],
        "refs": ["kb_index.json", "tool_routing_rules.yaml"],
        "templates": [],
        "when_to_use": "Trigger at D0 intake, on every new upload in /mnt/data, on every substantive user chat turn (user_inputs_ledger), on session resumption (> 24h pause), before phase transitions, or when generating a QDX XML export.",
        "checklist": [
            "Step 1 (Intake & Topological TOC Sync): Register 100% of uploaded artifacts via `ingest_file(..., intake_dir='/mnt/data/intake')` or `intake_toc_and_context.py` to emit `<src_id>_inventory.json` and `<src_id>_clean.md` (plus `<src_id>_nav.md` sidecar on >150 pages or >1.8 MiB) without altering originals.",
            "Step 2 (Mathematical Fidelity Proof): Run `verify_fidelity.py` on every `<src_id>_inventory.json` to verify 100% numeric & sign multiset invariance (`numeric_invariants_ok`) and exact `Lstart-Lend` Nav-Map pointers (`nav_pointers_ok`).",
            "Step 3 (Two-Pass Slicing & 100% Set Reconciliation): Inspect `slice_reader.py --nav-only`, systematically read every unit/sheet/ghost page with `--mark-consumed` (`scan_coverage == 1.0`), resolve `<50`-alnum `ocr_required_pages` or `PENDING_VISION` items, and lock via deterministic `mark_source_complete()`.",
            "Step 4 (User-Input Ledger & Quality Gates): Archive every substantive user turn via `log_user_input()` (`INP-xxx`), resolve to `CONSUMED_100PCT` via `mark_user_input_consumed()` with verified `EV-xxx`, run `audit_case()`, and refresh `/mnt/data/case_briefing.md` via `save_master()`.",
        ],
        "workflow": [
            "Initialize or load `/mnt/data/case_kb_master.json` using `create_empty_case()`.",
            "Run `ingest_file(master, path, role, intake_dir='/mnt/data/intake')` (or `intake_toc_and_context.py`) followed immediately by `verify_fidelity.py --inventory /mnt/data/intake/<src_id>_inventory.json`.",
            "For multi-page (>15 pages) or multi-sheet files, run `slice_reader.py --nav-only` and consume all `required_unit_ids` (`--pages`, `--section`, `--sheet`, `--lines` with `--mark-consumed`), resolve any `OCR_OR_VISION_REQUIRED` / `PENDING_VISION` flags via `resolve_ocr_or_vision()`, and verify completion via `mark_source_complete()`.",
            "Log every substantive user turn with `log_user_input()`, bind extracted facts to `EV-xxx` via `mark_user_input_consumed()`, validate `audit_case()` (`0` open `CRITICAL` hard stops), and persist `/mnt/data/case_briefing.md` (with the 100% Context Coverage bar) via `save_master()`.",
        ],
        "constraints": [
            "MUST NEVER overwrite original uploaded files or mark a source `PROCESSED_100PCT` when `scan_coverage < 1.0`, `numeric_invariants_ok == False`, or `ghost_pages` / `ocr_required_pages` / `PENDING_VISION` remain unresolved.",
            "MUST NEVER evaluate active uploaded case files solely through File Search or leave `user_inputs_ledger` entries in `PENDING` status before sign-off.",
            "MUST NEVER accept human/operator error alone as D4 root cause or retraining alone as D5 permanent corrective action.",
            "MUST preserve Human-in-the-Loop approval (`PENDING_HUMAN_REVIEW`) for formal sign-offs.",
        ],
    },
    {
        "name": "8d-initial-escalation-evaluation",
        "description": "D0/D2/D3 automotive escalation evaluator scoring Severity (SEV-1..4) x Scope (SCOPE-1..4) across L0_GREEN..L3_RED with safety overrides and Precautionary Hold on missing inputs.",
        "standards_mapped": ["AIAG-VDA FMEA (S=8/9/10)", "VDA PSCR", "OEM CSR Escalation Tiers"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run escalation_evaluator.py against case_kb_master.json and escalation_rules.yaml."},
        ],
        "optional_tools": [
            {"tool": "ask_user_question", "purpose": "Collect missing safety, field, multi-OEM, or clean-point answers when PRECAUTIONARY_HOLD fires."},
            {"tool": "pptx-brand-skill", "purpose": "Optional companion skill to build an executive briefing deck on L2_ORANGE or L3_RED tiers."},
        ],
        "scripts": ["escalation_evaluator.py", "case_kb_manager.py"],
        "refs": ["escalation_rules.yaml"],
        "templates": [],
        "when_to_use": "Trigger at D0 intake, after D2 characterization, after D3 containment balance updates, or whenever safety, field exposure, or line-stop risk changes.",
        "checklist": [
            "Provide explicit values or None for critical fields (`safety_regulatory_risk`, `field_exposure`, `multi_oem_impact`, `clean_point`).",
            "Confirm `L0_GREEN` is blocked via `PRECAUTIONARY_HOLD` whenever critical inputs are missing.",
            "Persist `escalation_history` and `current_escalation` into `/mnt/data/case_kb_master.json`.",
            "Present notification drafts marked `HUMAN_CONFIRMATION_REQUIRED` with transparent EV-xxx rationale.",
        ],
        "workflow": [
            "Assemble D0/D2/D3 input dictionary from `/mnt/data/case_kb_master.json`.",
            "Call `evaluate_escalation(master, inputs, pass_id='PASS_D0'|'PASS_D2'|'PASS_D3')`.",
            "Call `persist_escalation_and_briefing(master, result)` so `/mnt/data/case_briefing.md` shows the active escalation tier.",
            "If `precautionary_hold` is True, ask at most 2-3 bundled clarification questions.",
        ],
        "constraints": [
            "MUST NEVER return L0_GREEN while safety, field, multi-OEM, or clean-point status is unknown.",
            "MUST NEVER trigger autonomous external customer or management notifications without `HUMAN_CONFIRMATION_REQUIRED`.",
        ],
    },
    {
        "name": "8d-multimodal-vision-inspector",
        "description": "Multimodal defect photo, microsection, GD&T drawing & plot inspector with lossless 2x2 crops, unreadable flags, and strict VISUAL_OBSERVATION vs. DERIVED_HYPOTHESIS separation.",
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
        "description": "D4 root cause validator for 6M Ishikawa governance, Kepner-Tregoe IS/IS-NOT distinctions, separate RCO/RCE 3-Legged 5-Why reverse-logic checks, and Slate Mermaid RCA/FTA diagrams.",
        "standards_mapped": ["IATF 16949:2016 (10.2.3)", "AIAG CQI-20", "VDA Volume 8D"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run rca_validator.py and mermaid_8d.py for deterministic RCA and diagram checks."},
        ],
        "optional_tools": [
            {"tool": "artifacts", "purpose": "Render validated Ishikawa 6M + 5-Why Hybrid or FTA Mermaid diagrams."},
            {"tool": "rethink-context", "purpose": "Optional companion skill ONLY on D4 dead-ends or Frame-Lock suspicion."},
        ],
        "scripts": ["mermaid_8d.py", "rca_validator.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger during D2 IS/IS-NOT structuring and D4 root cause modeling to verify 6M coverage, reverse-logic causation, and Mermaid output.",
        "checklist": [
            "Confirm KT IS/IS-NOT captures Distinctions and Changes across What, Where, When, and Extent.",
            "Verify 6M coverage levels (`HIGH`/`MEDIUM`/`LOW`/`NONE`) and surface Gap Alert when >= 2 branches are LOW/NONE.",
            "Maintain strictly separate chains for Occurrence (RCO) and Non-Detection/Escape (RCE).",
            "Execute `run_5why_reverse_test()` and clamp Mermaid node labels <= 44 characters.",
        ],
        "workflow": [
            "Build 6M dictionary across `Man`, `Machine`, `Method`, `Material`, `Measurement`, `Milieu`.",
            "Run `validate_rca_package(ishikawa_6m, rco_chain, rce_chain, kt_rows)` to verify separation and reverse logic.",
            "Render `render_ishikawa_5why_hybrid()` or `render_fta()` in clean Slate styling for Artifact display.",
        ],
        "constraints": [
            "MUST NEVER merge RCO and RCE into one generic 5-Why chain.",
            "MUST NEVER stop a 5-Why chain below depth 3 or treat operator error as a root cause without systemic cause.",
        ],
    },
    {
        "name": "8d-stats-and-msa",
        "description": "Zero-LLM-Math automotive statistics: MSA Type 1 (Cg/Cgk), VDA 5 Gage R&R, Cohen's Kappa, SPC (Cp/Cpk) + Shapiro-Wilk, Welch/MWU/Fisher/FDR, and c=0 Binomial/Hypergeometric plans.",
        "standards_mapped": ["VDA Volume 5 (2021)", "AIAG MSA 4th Ed.", "AIAG-VDA SPC (2026)", "IATF 16949 SI 20"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Execute stats_8d.py calculations inside /mnt/data (Zero-LLM-Math)."},
        ],
        "optional_tools": [
            {"tool": "calculator", "purpose": "Use Calculator instead of Python for trivial L1 PPM, scrap %, or day-delta arithmetic."},
            {"tool": "wolfram", "purpose": "Independent cross-check of symbolic distributions using strictly anonymized numeric inputs."},
        ],
        "scripts": ["stats_8d.py"],
        "refs": [],
        "templates": [],
        "when_to_use": "Trigger during D2 measurement capability validation, D4 Good-vs-Bad comparison / multi-factor hypothesis screening, or D6 effectiveness and c=0 sampling proof.",
        "checklist": [
            "Validate measurement capability (`msa_type1_cg_cgk`, `msa_vda5_gage_rr`, or `cohens_kappa >= 0.75`) BEFORE interpreting defect statistics.",
            "Check normality (`shapiro_p >= 0.05`) before relying solely on Cp/Cpk or parametric t-tests.",
            "Apply Benjamini-Hochberg FDR correction (`benjamini_hochberg_fdr`) when testing multiple D4 hypotheses.",
            "Verify D6 zero-defect sample plans via `c0_sample_size_binomial` or `c0_sample_size_hypergeometric`.",
        ],
        "workflow": [
            "Load validated dataset from `/mnt/data` (or clean numeric arrays provided by user).",
            "Call relevant `stats_8d.py` functions without performing mental or inline LLM arithmetic.",
            "Store rounded quantitative summary metrics back into `/mnt/data/case_kb_master.json` with source reference.",
        ],
        "constraints": [
            "MUST NEVER estimate p-values, Cpk, Kappa, or c=0 sample sizes mentally (Zero-LLM-Math).",
            "MUST NEVER transmit part numbers, customer names, or raw confidential CSVs to Wolfram.",
        ],
    },
    {
        "name": "8d-fmea-cp-ppf-advisor",
        "description": "AIAG-VDA 2019 FMEA Action Priority (H/M/L, never RPN), AIAG Control Plan 2024 readiness (Poka-Yoke, Red-Rabbit, Safe Launch, PTC), and VDA Volume 2 PPA / PPAP trigger checks.",
        "standards_mapped": ["AIAG-VDA FMEA (2019)", "AIAG Control Plan (1st Ed. 2024)", "VDA Volume 2 PPA (7th Ed. 2026)", "IEC 82079-1 SAFE"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run fmea_ap_engine.py deterministically for AP lookup, CP 2024 readiness, and PPA triggers."},
        ],
        "optional_tools": [
            {"tool": "file_search", "purpose": "Consult KB-12 (CQI-18) and KB-13 (VDA 6.3 / Core Tools 2024-2026) when detailing prevention rows."},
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
        "description": "Supplier & internal 8D report auditor scoring all 12 VDA Volume 8D columns (Basic OK/NOK where 1 NOK = overall NOK + Excellence %) and screening 21 OEM SQE rejection triggers.",
        "standards_mapped": ["VDA Volume 8D (2018)", "IATF 16949 SI 20", "Automotive SQE Rejection Criteria"],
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
        "when_to_use": "Trigger when reviewing an incoming supplier 8D report for acceptance/rejection OR before submitting an authored 8D report to an OEM portal.",
        "checklist": [
            "Score all 12 VDA 8D columns (`General`, `D1`..`D8`) for Basic (`OK`/`NOK`) and Excellence (`0-100%`).",
            "Enforce unweighted rule: any single `NOK` column forces `overall_basic = 'NOK'`.",
            "Surface all triggered SQE rejection points (e.g., future tense D3, human-error D4, retraining-only D5).",
            "Flag critical OEM submissions for fresh-context VDA 6.3 / Frame-Lock cross-check.",
        ],
        "workflow": [
            "Parse supplier or active case payload into structured discipline dictionary.",
            "Run `score_8d_report(report)` using `vda_8d_assessment_rubric.json`.",
            "If `overall_basic == 'NOK'`, output evidence gaps and constructive `supplier_rejection_draft` for human review.",
        ],
        "constraints": [
            "MUST NEVER pass an 8D report as Overall Basic `OK` if any single discipline column is `NOK`.",
            "MUST maintain legally neutral, evidence-based tone without accusing individuals.",
        ],
    },
    {
        "name": "8d-vda63-process-auditor",
        "description": "VDA 6.3:2023 P6 & P7 process auditor scoring {0,4,6,8,10} with automatic (*) asterisk and <70%/<80% downgrade rules plus a 150-250 word Frame-Lock steelman counter-argument.",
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
        "when_to_use": "Trigger before closing critical OEM 8D reports (Pre-D3/D5/D8), on repeat defects, on L3_RED cases, or when conducting VDA 6.3 P6/P7 process verification.",
        "checklist": [
            "Accept only `{0, 4, 6, 8, 10}` question scores (`None` for non-applicable).",
            "Enforce automatic downgrade to `B` on any `(*)` score=4, non-`(*)` score=0, or element `[70%, 80%)`.",
            "Enforce automatic downgrade to `C` on any `(*)` score=0 or element `< 70%`.",
            "Generate 150-250 word Frame-Lock steelman challenge before final OEM submission.",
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
        "name": "8d-vda-aiag-excel-suite",
        "description": "English VDA/AIAG .xlsx report generator (2-sheet 8D Report + Attachments with proportional PNGs, 3-Legged 5-Why, 6M Ishikawa, Quality Alert) verified via OOXML verify_xlsx().",
        "standards_mapped": ["VDA Volume 8D (2018)", "AIAG CQI-20", "OOXML Integrity Standard"],
        "required_tools": [
            {"tool": "execute_code", "purpose": "Run export_8d_suite.py in /mnt/data to build and OOXML-verify Excel outputs."},
        ],
        "optional_tools": [
            {"tool": "ask_user_question", "purpose": "Confirm deliverable format (Excel vs. PPTX/DOCX) when ambiguous."},
        ],
        "scripts": ["export_8d_suite.py"],
        "refs": ["template_registry.json"],
        "templates": [
            "VDA_AIAG_8D_Report_Template_EN.xlsx",
            "AIAG_VDA_5Why_3Legged_Template_EN.xlsx",
            "VDA_AIAG_Ishikawa_6M_Template_EN.xlsx",
            "VDA_AIAG_Quality_Alert_Template_EN.xlsx",
        ],
        "when_to_use": "Trigger when the user requests official 8D, 5-Why, 6M Ishikawa, or Quality Alert `.xlsx` exports.",
        "checklist": [
            "Confirm export language is strictly `'en'` (`export_report(..., lang='en')`).",
            "Route all structured text to Sheet 1 (`8D Report`) and all visual attachments/plots strictly to Sheet 2 (`Attachments`).",
            "Verify automatic `[see Attachment A1: ...]` cross-references and proportional non-overlapping PNG scaling.",
            "Confirm `verify_xlsx()['status'] == 'PACKAGE_CHECK_PASSED'` and zero `#NAME?`/`#REF!`/`#VALUE!` errors.",
        ],
        "workflow": [
            "Map active case fields from `/mnt/data/case_kb_master.json` into template keys.",
            "Call `export_report(template_key, data, out_path, lang='en', attachments=...)` (never overwrite template path).",
            "Provide the generated `.xlsx` download path along with the `PACKAGE_CHECK_PASSED` verification status.",
        ],
        "constraints": [
            "MUST NEVER overlay photos or plots onto Sheet 1 (`8D Report`) or break Sheet 2 formula links.",
            "MUST NEVER overwrite source templates in `references/templates/` (No-Same-Filename-Overwrite).",
            "MUST NEVER accept non-English export language codes in this open-source suite (`ValueError`).",
        ],
    },
    {
        "name": "automotive-risk-assessment-v3",
        "description": "4-module Automotive Risk Assessment v3.1 (5x5 matrix without N0 lock, FMEA_ORDINAL_ONLY guard, disjoint containment balance, 95% Wilson cap, PSCR gate) exported to clean .xlsx.",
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
        "All-in-one automotive 8D & Risk Assessment v3.1 skill bundling 100% TOC/file intake, vision, "
        "statistics, FMEA/8D/VDA 6.3 audits, and verified VDA/AIAG .xlsx exports in /mnt/data."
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
                {"tool": "execute_code", "purpose": "Run all 17 deterministic Python scripts inside /mnt/data Stateful Conversation Workspace."},
            ],
            "optional": [
                {"tool": "vision", "purpose": "Analyze uploaded photos, microsections, drawings, schematics, and plots."},
                {"tool": "calculator", "purpose": "L1 PPM, scrap %, and D3 quick balance arithmetic."},
                {"tool": "wolfram", "purpose": "Anonymized symbolic statistics and physics unit checks."},
                {"tool": "file_search", "purpose": "Query 20-file KB via references/kb_index.json (never query active uploads)."},
                {"tool": "web_search", "purpose": "Anonymized lookup of public IATF SIs, CSR updates, or recalls."},
                {"tool": "ask_user_question", "purpose": "Sparse 1-click Choice Architecture (<= 3 options)."},
                {"tool": "artifacts", "purpose": "Render interactive Mermaid diagrams, briefings, and scorecards."},
            ],
        },
        "standards_mapped": [
            "IATF 16949:2016+SI20",
            "VDA Volume 8D / 4 / 5 / 6.3:2023 / 2 (2026) / 7 QDX / 20 AIQM",
            "AIAG CQI-20 / CQI-18 / Control Plan 2024 / AIAG-VDA FMEA 2019",
            "ISO 31000 / VDA PSCR / TISAX / EU AI Act / OWASP LLM 2026",
        ],
    }
    yaml_block = yaml.safe_dump(fm, sort_keys=False, allow_unicode=False).strip()
    skills_list = "\n".join(f"- **{s['name']}:** {s['description']}" for s in SKILL_SPECS)

    body = (
        f"# Blame the Process - All-in-One Automotive 8D & Risk Skill\n\n"
        f"## Runtime & Tool Context\n"
        f"- **Author:** `{AUTHOR}` | **License:** `{LICENSE}` | **Version:** `{SKILL_VERSION}`\n"
        f"- **LibreChat Compatibility:** Minimum `{MIN_LIBRECHAT_VERSION}` | Recommended `{REC_LIBRECHAT_VERSION}`\n"
        f"- **Deployment Mode:** Single-slot fallback bundle combining all 10 modular skills (prefer the 10 individual ZIPs for maximum Progressive Disclosure efficiency).\n\n"
        f"## Bundled Capabilities\n{skills_list}\n\n"
        f"## Required Execution Checklist\n"
        f"- [ ] Maintain `/mnt/data/case_kb_master.json` as Single Source of Truth with SHA-256 & 100% TOC/Fidelity/Ledger verification.\n"
        f"- [ ] Enforce Zero-LLM-Math (`Calculator`, `Wolfram`, `stats_8d.py`, `risk_excel_generator_v3_1.py`).\n"
        f"- [ ] Enforce 100% English `.xlsx` exports via `verify_xlsx() == PACKAGE_CHECK_PASSED`.\n"
        f"- [ ] Keep all release, PPA, escalation, and D8 decisions strictly `PENDING_HUMAN_REVIEW`.\n\n"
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

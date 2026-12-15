# Blame the Process — Automotive 8D & Risk Assistant (`v1.5.0`)

> **Human-centered, audit-ready VDA / AIAG / IATF 16949 problem-solving toolkit & `agentskills.io` modular skills enforcing neuro-symbolic Zero-LLM-Math, Minitab-equivalent SPC 2026 / Crossed Gage R&R, 4-Level Escalation, Customer SQE Wording Shield, and Pure 2-Sheet English Excel + `Case_Backup_Handoff.md` across LibreChat, Google Gemini, OpenAI, Anthropic Claude, and Open WebUI.**

- **Author:** `drgoyo`
- **License:** MIT ([LICENSE](LICENSE)) | Third-Party Notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- **Prompt / Release Version:** `Prompt v3.5.0` (`2,795` `o200k_base` runtime body tokens `<= 2,800`, static CAPC prefix + Top-30% primacy) / `Release v1.5.0`
- **Skill Standard:** [`agentskills.io`](https://agentskills.io) (`SKILL.md` open standard — 11 modular specialist skills + multi-skill orchestrator, all descriptions verified `<= 200` chars with `"Do not use for..."`)
- **Distribution Directories:** [`dist_librechat/`](dist_librechat/) (reference core) & [`dist_platforms/`](dist_platforms/) (5 turnkey platform targets)
- **Local Python Runtime:** Strictly project-local `uv` / `.venv` (no admin rights, no global `pip`)

---

## Supported Platforms & Quick-Start Matrix (Dec 2026)

All 5 platform packages are compiled deterministically from a **single `agentskills.io`-compliant canonical core** via [`scripts_factory/06_build_multiplatform_releases.py`](scripts_factory/06_build_multiplatform_releases.py):

| Ecosystem (Dec 2026) | Supported Surfaces | Package Directory & Release Asset | Setup Guide |
| :--- | :--- | :--- | :--- |
| **1. LibreChat** *(Reference Baseline)* | LibreChat `>= v0.8.8` (`v0.8.9+`) Agent Builder + ClickHouse Stateful Workspace (`/mnt/data`) + flat `pgvector` File Search + 7 Native Tools | [`dist_platforms/librechat/`](dist_platforms/librechat/) / `Blame_the_Process_LibreChat_v1.5.0.zip` | [`SETUP_LIBRECHAT.md`](dist_platforms/librechat/SETUP_LIBRECHAT.md) |
| **2. Google Gemini** | **Gemini Apps Web Skills** (`Menu > Customize > Skills > Create > Upload`), **Gemini CLI** & **Google Antigravity** (`.agents/skills/` + `GEMINI.md`) | [`dist_platforms/gemini/`](dist_platforms/gemini/) / `Blame_the_Process_Gemini_v1.5.0.zip` | [`SETUP_GEMINI.md`](dist_platforms/gemini/SETUP_GEMINI.md) |
| **3. OpenAI** | **ChatGPT Projects + Code Interpreter** (full Python/Excel execution via `blame_the_process_toolkit.zip`), **ChatGPT Plugins / Skills** (`@plugin-creator` / `Upload plugin`), & **OpenAI Codex CLI** (`.agents/skills/` + `AGENTS.md`) | [`dist_platforms/openai/`](dist_platforms/openai/) / `Blame_the_Process_OpenAI_v1.5.0.zip` | [`SETUP_OPENAI.md`](dist_platforms/openai/SETUP_OPENAI.md) |
| **4. Anthropic Claude** | **Claude.ai Custom Skills** (`Customize > Plugins > Skills` + Code Execution & File Creation), **Claude Projects**, & **Claude Code** (`.claude/skills/` + `CLAUDE.md`) | [`dist_platforms/claude/`](dist_platforms/claude/) / `Blame_the_Process_Claude_v1.5.0.zip` | [`SETUP_CLAUDE.md`](dist_platforms/claude/SETUP_CLAUDE.md) |
| **5. Open WebUI** | Open WebUI `>= v0.12.0` native `Workspace > Skills` (`.zip` with `references/` & `$skillname`), `Workspace > Models` JSON, flat `Workspace > Knowledge`, & optional Python Tool bridge | [`dist_platforms/openwebui/`](dist_platforms/openwebui/) / `Blame_the_Process_OpenWebUI_v1.5.0.zip` | [`SETUP_OPENWEBUI.md`](dist_platforms/openwebui/SETUP_OPENWEBUI.md) |

> **Universal Bundle:** `Blame_the_Process_Universal_MultiPlatform_v1.5.0.zip` bundles all 5 platform archives, checksums (`SHA256SUMS.txt`), and the 12-slide executive presentation JSON in one download.

---

## 1. Project Overview & Core Architecture Pillars (`v1.5.0`)

Modern automotive quality teams fight two simultaneous battles: tight customer portal deadlines (**Clock 1**) and rigorous physical root-cause proof (**Clock 2**). Generic AI chatbots fail because they hallucinate statistics, cave in to `"operator error"` shortcuts, flood engineers with false SPC alarms, or scold users like bureaucratic compliance bots. **Blame the Process** reverses that dynamic through six architectural pillars:

1. **Neuro-Symbolic Zero-LLM-Math & Minitab-Equivalent SPC 2026 / MSA (`8d-stats-and-msa`):** **Calculator**, **Wolfram**, and **22 offline Python engines** handle 100% of calculations (`ddof=1` across all sample SDs), featuring **14-distribution MLE identification** (with **3P degenerate boundary guard** falling back automatically to 2P or Chou Johnson `SU/SB/SL`), **6-panel Capability Sixpack** with anti-alert-fatigue default `alarm_profile='standard_rule1'` (Rules 2-8 surfaced calmly as `diagnostic_hints[]`), harmonized **AIAG-VDA SPC (July 2026) & ISO 22514-2** dual view (`.G` quantile / `.Z` score + `Cwk` alongside `Cp/Cpk` & `Pp/Ppk`), **Crossed 2-Way ANOVA Gage R&R** (`alpha=0.25` pooling, `xbar_pct_outside_limits >= 50%` discrimination anti-trap), VDA 5, Cohen's/Fleiss' Kappa, and `c=0` Binomial/Hypergeometric plans.
2. **Partner-Not-Police UX & Customer SQE Wording Shield (`8d-customer-wording-and-audit-shield`):** Acts as a loyal engineering co-author that strips customer SQE rejection triggers and AI-chatbot cliches, applies honesty-bound Systemic Reframing, builds portal-safe Clock-1 interims citing real `REJECTED_BY_DATA` ruled-out paths, and preserves QE-supplied document references via `SOFT_NUDGE_UNLINKED_REF` (zero policing words, zero employee profiling per EU AI Act Art. 4 & 50).
3. **3-Step Context Understanding Gate & Mathematical 100% Intake (`8d-case-core`):** Non-destructively parses `.pdf`, `.xlsx`, `.csv`, `.docx`, `.md`, `.txt`, `.eml`, and images (`intake_toc_and_context.py`), proves 100% numeric multiset invariance (`verify_fidelity.py`), tracks `slice_reader.py --mark-consumed` (`scan_coverage == 1.0`), separates `OBSERVATION | SOURCE_STATEMENT | HYPOTHESIS` and `CONFIRMED_BY_TEST | REJECTED_BY_DATA`, and mirrors `Understood / Applicable Technical Specs / Open Gaps` via `ask_user_question`.
4. **4-Level Complaint Escalation Matrix (`Level 0-4`) & 4-Module Risk Assessment v3.1:** `8d-initial-escalation-evaluation` computes Customer `Severity (1..4)` x Manufacturing Plant Quality `A & B (1..3)` -> `Level 0..4` (`PROVISIONAL_MISSING_INPUTS` corridor when A/B are pending, automatic 9-field English email draft at `Level >= 3`, and **`SEND EMAIL WITHOUT ATTACHMENTS`** at `Level 4`). `automotive-risk-assessment-v3` evaluates 5x5 risk & probability chains without quantity locks, blocks `FMEA_ORDINAL_ONLY`, caps detection via 95% Wilson lower bound, and gates PSCR review (`PENDING_HUMAN_REVIEW`).
5. **Pure Two-Sheet English Excel & Separate `Case_Backup_Handoff.md` (`8d-vda-aiag-excel-suite`):** Sheet 1 (`8D Report`) remains 100% customer-pure (zero images, zero internal JSON markers; `> 900`-char texts write an evidence-preserving summary on Sheet 1 and place 100% unabridged `OVERFLOW_FULL_TEXT` on Sheet 2), Sheet 2 (`Attachments`) embeds `< 800 KiB` collision-free `_v01_<sha8>.png` plots, `D6_PROPOSED_ACTION_LOCK` prevents exporting `PROPOSED` ideas into D6, and `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` enables instant lossless session recovery or cross-agent handoff (plus emergency fallback rehydration from pure customer `.xlsx` files).
6. **Flat Single-Folder `File Search` KB (`0` Subfolders) & TISAX / OWASP LLM 2026 Isolation:** All **24 numbered Markdown guides** + `00_kb_navigation_index.json` live in a single flat directory (`dist_librechat/02_file_search_kb/`, `0` subdirectories) for one-shot multi-select upload. Optional `spec-research-subagent` enforces `share_files: false` and `attachments_forwarded: False`.

---

## 2. How to Implement in LibreChat & Locally

### 2.1 Quick-Reference Matrix: Which Artifact Goes Into Which LibreChat Component?

| File / Folder in `dist_librechat/` | Target Component in LibreChat | Exact Implementation Steps | Critical Do-Not-Do Warning |
| :--- | :--- | :--- | :--- |
| `01_prompts/00_main_blame_the_process_system_prompt.md` | **Agent Builder -> Instructions** | Copy ONLY the prompt body below the second `---` delimiter (`2,795` `o200k_base` tokens `<= 2,800`) and save the agent first. | Do NOT paste YAML frontmatter metadata as agent instructions. |
| `02_file_search_kb/` (`24` flat `.md` files + `00_kb_navigation_index.json`) | **Agent Builder -> File Search (pgvector)** | Select all 25 flat files (`0` subfolders) in one multi-select upload so `pgvector` indexes Tier-1 (`18` docs) before Tier-2 (`6` docs). | NEVER upload `.xlsx` templates or confidential live claim files into File Search. |
| `03_librechat_skills/*.zip` (`11` modular ZIPs or `blame-the-process-all-in-one-skill.zip`) | **LibreChat -> Skills (Progressive Disclosure)** | Upload all **11 individual skill ZIPs** (recommended) or the All-in-One fallback ZIP and bind them to the agent. | Do NOT separately pre-upload `.py` scripts or `.xlsx` templates directly into Code Interpreter. |
| Companion Skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) | **Agent Builder -> Companion Skills (Optional)** | Attach existing companion skills if installed in your instance. | Do NOT re-pack third-party skills into custom skill ZIPs. |
| **7 Native LibreChat Tools** (`Calculator`, `Wolfram`, `Code Interpreter`, `File Search`, `Web Search`, `ask_user_question`, `Artifacts`) | **Agent Builder -> Tools & Capabilities** | Enable all 7 capabilities; set Code Interpreter to **Stateful Conversation Workspace (`/mnt/data`)** (`>= v0.8.8`); keep external `Artifacts` link sharing disabled by default. | Do NOT expect runtime `pip install` inside offline ClickHouse Code Interpreter; use a regular persistent chat for multi-day 8D work. |
| **Optional Subagent (`spec-research-subagent`)** | **Agent Builder -> Subagents (Optional)** | Configure `01_prompts/subagent_handoff_contracts.json` (`Technical Specification Research Subagent`, `share_files: false`, `attachments_forwarded: false`). | Never forward binary/image attachments to text-only spec subagents or auto-copy internal spec IDs into external customer reports. |
| **Live Case Files, Photos & Backup Handoffs** | **Chat -> Upload to Code Environment / Vision** | Upload defect CSVs, XLSX logs, PDFs, DOCX, EML, photos, GD&T drawings, or `*_Case_Backup_Handoff_*.md` directly in the chat workspace. | NEVER analyze active case attachments via File Search alone. |
| `05_management_presentation/blame_the_process_management_deck_en.json` | **Executive Presentation Generator** | Feed into `pptx-brand-skill` (or a Slide Builder) to render the 12-slide `.pptx` executive overview deck. | Keep *Automotive Engineering Slate* palette tokens (`#253746`, `#59788E`, `#A0AAB2`, `#F4F6F8`). |

### 2.2 Local Development, Multi-Platform Compilation & Testing (`uv` Without Admin Rights)

```bash
# Install isolated project dependencies from pyproject.toml
uv sync

# Re-generate clean VDA/AIAG templates & flat 24-file File Search KB
uv run scripts_factory/01_generate_vda_aiag_templates.py
uv run scripts_factory/02_build_english_kb.py
uv run scripts_factory/03_validate_file_search_kb.py
uv run scripts_factory/04_build_kb_navigation_index.py

# Package 11 canonical skills + compile all 5 platform distributions & 6 release ZIPs
uv run scripts_factory/04_package_modular_skills.py
uv run scripts_factory/06_build_multiplatform_releases.py

# Run strict public-release zero-leak gate & full pytest firewall + E2E test suite
uv run scripts_factory/99_public_release_gate.py
uv run pytest -v
```

---

## 3. Technical Architecture & Data Flow

```mermaid
flowchart LR
  QE["Quality Engineer (Any Chat Language)"] --> AGENT["Blame the Process Agent<br/>(Prompt v3.5.0: 2,795 o200k_base Tokens)"]
  AGENT --> CALC["Calculator (L1 Math)"]
  AGENT --> WOLF["Wolfram (Anonymized Math)"]
  AGENT --> FS["Flat File Search (24 KB Docs + Index, 0 Subfolders)"]
  AGENT --> WEB["Web Search (Anonymized Norms/Recalls)"]
  AGENT --> ASK["ask_user_question (3-Step Context Gate)"]
  AGENT --> ART["Artifacts (Mermaid / Scorecards, Sharing Off)"]
  AGENT --> CODE["Code Interpreter (/mnt/data Stateful Workspace)"]
  AGENT -. "Optional (share_files: false, text-only)" .-> SPEC["spec-research-subagent"]

  subgraph MODULAR_SKILLS["11 Loosely Coupled Modular Skills (22 Scripts) via case_kb_master.json"]
    S1["8d-case-core (100% TOC, Gate & Handoff)"]
    S2["8d-initial-escalation-evaluation (Level 0-4)"]
    S3["8d-multimodal-vision-inspector"]
    S4["8d-rca-ishikawa-5why (FB Y/N/? & Fishbone PNG)"]
    S5["8d-stats-and-msa (Minitab Sixpack & ANOVA GRR)"]
    S6["8d-fmea-cp-ppf-advisor"]
    S7["8d-report-auditor-and-scorer"]
    S8["8d-vda63-process-auditor"]
    S9["8d-customer-wording-and-audit-shield"]
    S10["8d-vda-aiag-excel-suite (Pure 2-Sheet .xlsx)"]
    S11["automotive-risk-assessment-v3"]
  end

  CODE --> MODULAR_SKILLS
  MODULAR_SKILLS --> OUT["Pure 2-Sheet English .xlsx + Case_Backup_Handoff.md<br/>(verify_xlsx == PACKAGE_CHECK_PASSED)"]
```

---

## 4. Complete Component & File Reference (`v1.5.0`)

- **Prompts (`dist_librechat/01_prompts/`):**
  - `00_main_blame_the_process_system_prompt.md`: Main assistant prompt (`v3.5.0`, `2,795` `o200k_base` runtime body tokens `<= 2,800`, static CAPC prefix + Top-30% primacy).
  - `subagent_handoff_contracts.json`: Optional non-mandatory `spec-research-subagent` (`Technical Specification Research Subagent`, 9-field text-only handoff, `share_files: false`, `attachments_forwarded: false`).
- **Flat File Search Knowledge Base (`dist_librechat/02_file_search_kb/`, `0` Subfolders):**
  - `00_kb_navigation_index.json` + **24 flat, two-digit-numbered clean-room English Markdown files** (`18` `TIER_1_OPERATIVE` playbooks + `6` `TIER_2_FULL_STANDARD` guides; max section `1,496 <= 1,800` chars).
- **11 Modular `agentskills.io` Skills (`dist_librechat/03_librechat_skills/`, 22 Deterministic Python Scripts):**
  1. `8d-case-core` (`case_kb_manager.py`, `intake_toc_and_context.py`, `slice_reader.py`, `verify_fidelity.py`, `stats_8d.py`, `kb_index.json`, `tool_routing_rules.yaml`)
  2. `8d-initial-escalation-evaluation` (`escalation_evaluator.py`, `case_kb_manager.py`, `escalation_rules.yaml`)
  3. `8d-multimodal-vision-inspector` (`image_prep.py`, `vision_evidence_ingestor.py`, `case_kb_manager.py`)
  4. `8d-rca-ishikawa-5why` (`mermaid_8d.py`, `rca_validator.py`)
  5. `8d-stats-and-msa` (`stats_8d.py`, `spc_minitab_engine.py`, `capability_sixpack_plot.py`, `msa_anova.py`, `spc_msa_interpreter.py`, `capability_sixpack_interpretation_kb.md`, `msa_and_gage_rr_interpretation_kb.md`)
  6. `8d-fmea-cp-ppf-advisor` (`fmea_ap_engine.py`)
  7. `8d-report-auditor-and-scorer` (`audit_8d_report.py`, `case_kb_manager.py`, `vda_8d_assessment_rubric.json`)
  8. `8d-vda63-process-auditor` (`vda63_scorer.py`)
  9. `8d-customer-wording-and-audit-shield` (`wording_audit_shield.py`, `customer_wording_and_rejection_rules.yaml`)
  10. `8d-vda-aiag-excel-suite` (`export_8d_suite.py`, `case_kb_manager.py`, `template_registry.json`, 4 English VDA/AIAG templates)
  11. `automotive-risk-assessment-v3` (`risk_excel_generator_v3_1.py`, `run_risk_agent.py`, `risk_input_schema_v3.json`, `Automotive_Risk_Assessment_Template_EN.xlsx`)
- **Validation, Firewall & Executive Briefing (`tests/`, `dist_librechat/04_evals_and_setup/` & `05_management_presentation/`):**
  - [`test_public_sanitization_and_english_only.py`](tests/test_public_sanitization_and_english_only.py), [`test_end_to_end.py`](dist_librechat/04_evals_and_setup/tests/test_end_to_end.py), [`test_multiplatform.py`](dist_librechat/04_evals_and_setup/tests/test_multiplatform.py), [`EVAL_REPORT.md`](dist_librechat/04_evals_and_setup/EVAL_REPORT.md), [`librechat_setup_guide.yaml`](dist_librechat/04_evals_and_setup/librechat_setup_guide.yaml), [`DEPLOYMENT_CHECKLIST.md`](dist_librechat/04_evals_and_setup/DEPLOYMENT_CHECKLIST.md), and [`blame_the_process_management_deck_en.json`](dist_librechat/05_management_presentation/blame_the_process_management_deck_en.json).

---

*Licensed under the MIT License — Copyright (c) 2026 drgoyo and blame-the-process Contributors.*

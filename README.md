# Blame the Process — Automotive 8D & Risk Assistant (`v1.2.0`)

> **Human-centered, audit-ready VDA / AIAG / IATF 16949 problem-solving toolkit & `agentskills.io` modular skills enforcing neuro-symbolic Zero-LLM-Math across LibreChat, Google Gemini, OpenAI, Anthropic Claude, and Open WebUI.**

- **Author:** David Oertel
- **License:** MIT ([LICENSE](LICENSE)) | Third-Party Notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- **Skill Standard:** [`agentskills.io`](https://agentskills.io) (`SKILL.md` open standard — 10 modular specialist skills + multi-skill orchestrator, descriptions verified `<= 200` chars)
- **Distribution Directories:** [`dist_librechat/`](dist_librechat/) (reference core) & [`dist_platforms/`](dist_platforms/) (5 turnkey platform targets)
- **Local Python Runtime:** Strictly project-local `uv` / `.venv` (no admin rights, no global `pip`)

---

## Supported Platforms & Quick-Start Matrix (Dec 2026)

All 5 platform packages are compiled deterministically from a **single `agentskills.io`-compliant canonical core** via [`scripts_factory/06_build_multiplatform_releases.py`](scripts_factory/06_build_multiplatform_releases.py):

| Ecosystem (Dec 2026) | Supported Surfaces | Package Directory & Release Asset | Setup Guide |
| :--- | :--- | :--- | :--- |
| **1. LibreChat** *(Reference Baseline)* | LibreChat `>= v0.8.8` (`v0.8.9+`) Agent Builder + ClickHouse Stateful Workspace (`/mnt/data`) + `pgvector` File Search + 7 Native Tools | [`dist_platforms/librechat/`](dist_platforms/librechat/) / `Blame_the_Process_LibreChat_v1.2.0.zip` | [`SETUP_LIBRECHAT.md`](dist_platforms/librechat/SETUP_LIBRECHAT.md) |
| **2. Google Gemini** | **Gemini Apps Web Skills** (`Menu > Customize > Skills > Create > Upload`), **Gemini CLI** & **Google Antigravity** (`.agents/skills/` + `GEMINI.md`) | [`dist_platforms/gemini/`](dist_platforms/gemini/) / `Blame_the_Process_Gemini_v1.2.0.zip` | [`SETUP_GEMINI.md`](dist_platforms/gemini/SETUP_GEMINI.md) |
| **3. OpenAI** | **ChatGPT Projects + Code Interpreter** (full Python/Excel execution via `blame_the_process_toolkit.zip`), **ChatGPT Plugins / Skills** (`@plugin-creator` / `Upload plugin`), & **OpenAI Codex CLI** (`.agents/skills/` + `AGENTS.md`) | [`dist_platforms/openai/`](dist_platforms/openai/) / `Blame_the_Process_OpenAI_v1.2.0.zip` | [`SETUP_OPENAI.md`](dist_platforms/openai/SETUP_OPENAI.md) |
| **4. Anthropic Claude** | **Claude.ai Custom Skills** (`Customize > Plugins > Skills` + Code Execution & File Creation), **Claude Projects**, & **Claude Code** (`.claude/skills/` + `CLAUDE.md`) | [`dist_platforms/claude/`](dist_platforms/claude/) / `Blame_the_Process_Claude_v1.2.0.zip` | [`SETUP_CLAUDE.md`](dist_platforms/claude/SETUP_CLAUDE.md) |
| **5. Open WebUI** | Open WebUI `>= v0.12.0` native `Workspace > Skills` (`.zip` with `references/` & `$skillname`), `Workspace > Models` JSON, `Workspace > Knowledge`, & optional Python Tool bridge | [`dist_platforms/openwebui/`](dist_platforms/openwebui/) / `Blame_the_Process_OpenWebUI_v1.2.0.zip` | [`SETUP_OPENWEBUI.md`](dist_platforms/openwebui/SETUP_OPENWEBUI.md) |

> **Universal Bundle:** `Blame_the_Process_Universal_MultiPlatform_v1.2.0.zip` bundles all 5 platform directories, checksums (`SHA256SUMS.txt`), and the executive presentation JSON in one download.

---

## 1. Project Overview & Core Architecture Pillars

Modern automotive quality teams fight two simultaneous battles: intense OEM portal deadlines (**Clock 1**) and demanding physical root-cause proof (**Clock 2**). Traditional 8D chatbots fail because they hallucinate statistics, rush into "operator error" shortcuts, and feel like bureaucratic auditors. **Blame the Process** reverses that dynamic through five architectural pillars:

1. **Neuro-Symbolic Zero-LLM-Math & 100% Context Capture (`v1.2.0`):** The LLM coaches, structures, and generates drafts; **Calculator**, **Wolfram**, and **17 offline Python modules** handle 100% of PPM, SPC (`Cp/Cpk`), MSA (`Cg/Cgk`, VDA 5 `%GRR`, Cohen's Kappa), `c=0` sampling, AIAG-VDA Action Priority, VDA 8D / 6.3 scoring, 4-module Risk Assessment, and **mathematically verified 100% TOC, file upload, and user-input context capture** (`intake_toc_and_context.py`, `slice_reader.py`, `verify_fidelity.py`, `user_inputs_ledger`).
2. **Partner-Not-Police UX ("External Shield"):** Delivers an immediate **80% working draft** from available evidence, explicitly tags gaps with `[DATA MISSING]`, bundles <= 3 focused questions per turn, enforces 4 objective Hard Stops with constructive alternatives, and strictly bans employee or shift profiling (EU AI Act Art. 4 & 50).
3. **3-Gate Adaptive Tool Escalation (L1 to L4):** Defaults to lean L1 methods (5W2H, G8D state fork, D3 balance, 5-Why) and escalates cleanly to L2 (KT Is/Is-Not, 6M Ishikawa, CQI-18), L3 (MSA, SPC, Fisher/FDR), or L4 (4-Module Risk Assessment v3.1, FTA, Weibull) only on empirical triggers.
4. **Language Separation & Clean Two-Sheet Excel:** Conversational coaching mirrors the engineer's chat language (English default). Official VDA/AIAG `.xlsx` deliverables are exported strictly in **clean Engineering English (`en`)** using generic **2-Sheet 8D** (`8D Report` text + `Attachments` evidence/images) and standard templates verified by `verify_xlsx() == PACKAGE_CHECK_PASSED`.
5. **TISAX & OWASP LLM01/03/10:2026 Compliance:** Active case uploads remain isolated in `/mnt/data/case_kb_master.json` (SHA-256 manifest) and are never indexed by File Search or leaked to `Web Search` / `Wolfram`. Formal release, escalation, PPA, and recall gates always require `PENDING_HUMAN_REVIEW` / `HUMAN_CONFIRMATION_REQUIRED`.

---

## 2. How to Implement in LibreChat & Locally

### 2.1 Quick-Reference Matrix: Which Artifact Goes Into Which LibreChat Component?

| File / Folder in `dist_librechat/` | Target Component in LibreChat | Exact Implementation Steps | Critical Do-Not-Do Warning |
| :--- | :--- | :--- | :--- |
| `01_prompts/00_main_blame_the_process_system_prompt.md` | **Agent Builder -> Instructions** | Copy ONLY the prompt body below the second `---` delimiter (`2,188` tokens below frontmatter / `2,121` XML tokens `o200k_base`) and save the agent first. | Do NOT paste YAML frontmatter metadata as agent instructions. |
| `02_file_search_kb/` (`20` `.md` files + `00_kb_navigation_index.json`) | **Agent Builder -> File Search (pgvector)** | Upload all 20 clean-room English Markdown files and `00_kb_navigation_index.json` so `pgvector` indexes Tier-1/Tier-2 methodology guides cleanly (`1,500`-char target chunks). | NEVER upload `.xlsx` templates or confidential live claim files into File Search. |
| `03_librechat_skills/*.zip` (`10` modular ZIPs or `blame-the-process-all-in-one-skill.zip`) | **LibreChat -> Skills (Progressive Disclosure)** | Upload all **10 individual skill ZIPs** (recommended for token efficiency) or the All-in-One fallback ZIP and bind them to the agent. Each ZIP already contains its `SKILL.md`, `LICENSE`, scripts, references, and templates. | Do NOT separately pre-upload `.py` scripts or `.xlsx` templates directly into Code Interpreter (avoids filename collisions). |
| Companion Skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) | **Agent Builder -> Companion Skills (Optional)** | Select existing LibreChat companion skills if installed in your instance. | Do NOT re-pack third-party skills into custom skill ZIPs. |
| **7 Native LibreChat Tools** (`Calculator`, `Wolfram`, `Code Interpreter`, `File Search`, `Web Search`, `ask_user_question`, `Artifacts`) | **Agent Builder -> Tools & Capabilities** | Enable all 7 capabilities; set Code Interpreter to **Stateful Conversation Workspace (`/mnt/data`)** (`>= v0.8.8`). | Do NOT expect runtime `pip install` inside offline ClickHouse Code Interpreter; verify preinstalled packages in `librechat_setup_guide.yaml`. |
| **Optional Subagent (`Internal Spec RAG`)** | **Agent Builder -> Subagents (Optional)** | Configure `01_prompts/subagent_handoff_contracts.json` with `share_files: false` if your organization hosts internal engineering specifications. | No other subagents exist (`Web Search`, `FMEA`, and `VDA 6.3` run natively inside the main agent). |
| **Live Case Files & Photos (Daily Operation)** | **Chat -> Upload to Code Environment / Vision** | Upload defect CSVs, XLSX logs, PDFs, DOCX, EML, photos, microsections, and GD&T drawings directly in the chat workspace. | NEVER analyze active case attachments via File Search alone. |
| `05_management_presentation/blame_the_process_management_deck_en.json` | **Executive Presentation Generator** | Feed into `pptx-brand-skill` in LibreChat (or an internal Slide Builder) to render the 12-slide `.pptx` executive deck. | Keep *Automotive Engineering Slate* palette tokens (`#253746`, `#59788E`, `#A0AAB2`, `#F4F6F8`). |

### 2.2 Step-by-Step LibreChat Setup (Steps 1-7)

1. **Verify Sandbox Prerequisites:** Ensure LibreChat runs `>= v0.8.8` (recommended `v0.8.9+`) with ClickHouse Code Interpreter (`>= v0.8.7`), **Stateful Code Sessions (`Conversation Workspace`)**, and preinstalled Python packages (`pypdf`, `openpyxl`, `python-docx`, `pillow`, `pymupdf`, `numpy`, `scipy`, `pandas`, `pyyaml`, `jsonschema`, `matplotlib`). Enable `Artifacts` (`allow share artifacts` optional with TISAX notice).
2. **Create Agent:** Name the agent **Blame the Process — Automotive 8D & Risk Assistant** using a multimodal Vision + parallel-tool-capable model.
3. **Configure Instructions:** Paste the body of `dist_librechat/01_prompts/00_main_blame_the_process_system_prompt.md` and save.
4. **Enable Native Capabilities:** Activate `Calculator`, `Wolfram`, `Code Interpreter`, `File Search`, `Web Search`, `ask_user_question`, and `Artifacts`.
5. **Upload Knowledge Base:** Upload all **20 Markdown files** plus `00_kb_navigation_index.json` from `dist_librechat/02_file_search_kb/` to **File Search**.
6. **Upload Modular Skills:** Upload the **10 skill ZIPs** from `dist_librechat/03_librechat_skills/` (or `blame-the-process-all-in-one-skill.zip` if restricted to 1 slot) and attach optional companion skills (`rethink-context`, `pptx-brand-skill`, `docx-brand-skill`) and optional subagent `Internal Spec RAG` (`share_files: false`).
7. **Execute 4 Go-Live Smoke Tests:** Verify 100% TOC/Fidelity CSV & PDF intake (`intake_toc_and_context.py` + `verify_fidelity.py` + `case_kb_master.json`), D0 Precautionary Hold (`PRECAUTIONARY_HOLD` blocking premature `L0_GREEN`), Vision guardrail (`VISUAL_OBSERVATION` vs. `DERIVED_HYPOTHESIS`), and 2-Sheet `8D Report` + `Attachments` PNG `.xlsx` export (`verify_xlsx() == PACKAGE_CHECK_PASSED`). See [`DEPLOYMENT_CHECKLIST.md`](dist_librechat/04_evals_and_setup/DEPLOYMENT_CHECKLIST.md).

### 2.3 Local Development, Multi-Platform Compilation & Testing (`uv` Without Admin Rights)

```bash
# Install isolated project dependencies from pyproject.toml
uv sync

# Run full automated regression + multi-platform test suite
uv run pytest -v

# Re-generate clean VDA/AIAG templates & template_registry.json
uv run scripts_factory/01_generate_vda_aiag_templates.py

# Validate 20-file File Search KB chunks & rebuild navigation index
uv run scripts_factory/03_validate_file_search_kb.py
uv run scripts_factory/04_build_kb_navigation_index.py

# Repackage canonical skills + compile all 5 platform distributions & 6 release ZIPs
uv run scripts_factory/04_package_modular_skills.py
uv run scripts_factory/06_build_multiplatform_releases.py

# Run strict public-release cleanliness & English-only gate across all platforms & ZIPs
uv run scripts_factory/99_public_release_gate.py
```

---

## 3. Technical Architecture & Data Flow

```mermaid
flowchart LR
  QE["Quality Engineer (Any Chat Language)"] --> AGENT["Blame the Process Agent<br/>(System Prompt: 2,121 XML Tokens)"]
  AGENT --> CALC["Calculator (L1 Arithmetic)"]
  AGENT --> WOLF["Wolfram (Anonymized Math)"]
  AGENT --> FS["File Search (20 KB Docs + Index)"]
  AGENT --> WEB["Web Search (Anonymized CSR/IATF)"]
  AGENT --> ASK["ask_user_question (<= 3 Options)"]
  AGENT --> ART["Artifacts (Mermaid / Scorecards)"]
  AGENT --> CODE["Code Interpreter (/mnt/data Stateful Workspace)"]
  AGENT -. "Optional (share_files: false)" .-> SPEC["Internal Spec RAG Subagent"]

  subgraph MODULAR_SKILLS["10 Loosely Coupled Modular Skills via /mnt/data/case_kb_master.json"]
    S1["8d-case-core (100% TOC & Ledger)"]
    S2["8d-initial-escalation-evaluation"]
    S3["8d-multimodal-vision-inspector"]
    S4["8d-rca-ishikawa-5why"]
    S5["8d-stats-and-msa"]
    S6["8d-fmea-cp-ppf-advisor"]
    S7["8d-report-auditor-and-scorer"]
    S8["8d-vda63-process-auditor"]
    S9["8d-vda-aiag-excel-suite"]
    S10["automotive-risk-assessment-v3"]
  end

  CODE --> MODULAR_SKILLS
  MODULAR_SKILLS --> OUT["Verified English VDA/AIAG .xlsx Outputs<br/>(verify_xlsx == PACKAGE_CHECK_PASSED)"]
```

---

## 4. End-to-End 8D Lifecycle Walkthrough

```mermaid
flowchart TD
  D0["Pre-8D Triage & D0<br/>100% TOC Intake + Escalation Hold"] --> D1["D1 Cross-Functional Team"]
  D1 --> D2["D2 5W2H, KT Is/Is-Not, MSA/Kappa & Vision Inspection"]
  D2 --> D3["D3 Supply-Chain Balance, Clean Point & Quality Alert"]
  D3 --> D4["D4 6M Governance + Separate RCO/RCE 3x5-Why + Fisher/Welch"]
  D4 --> D5["D5 CQI-18 Poka-Yoke + Red-Rabbit + VDA 2 PPA Trigger"]
  D5 --> D6["D6 c=0 Binomial/Hypergeometric & Cpk Validation Before D3 Exit"]
  D6 --> D7["D7 AIAG-VDA AP (H/M/L) + Control Plan 2024 + Read-Across"]
  D7 --> D8["D8 VDA 8D 12-Column Audit + VDA 6.3 Frame-Lock Review"]
```

1. **Mathematical 100% Intake, Fidelity & Async 30s Resumption (`v1.1.0`):** Every upload (`.pdf`, `.xlsx`, `.csv`, `.docx`, `.md`, `.txt`, `.eml`, images) is parsed non-destructively by `intake_toc_and_context.py` into `/mnt/data/intake/<src_id>_inventory.json` and `<src_id>_clean.md` (with embedded Two-Pass Navigation Map `Lstart-Lend`, PDF `[p.N|pdf:M]` offset sync, `ghost_pages`, `<50`-alnum `OCR_OR_VISION_REQUIRED` flags, and 100% visible/hidden/veryHidden Excel sheet chunking). `verify_fidelity.py` proves 100% numeric multiset invariance, `slice_reader.py --mark-consumed` tracks `scan_coverage == 1.0`, `user_inputs_ledger` archives every substantive chat turn (`INP-xxx -> CONSUMED_100PCT`), and `/mnt/data/case_briefing.md` displays the live **100% Context Coverage Bar**.
2. **Pre-8D Triage & D0 Escalation:** `8d-initial-escalation-evaluation` scores Severity x Scope against `escalation_rules.yaml`. If `safety_regulatory_risk`, `field_exposure`, `multi_oem_impact`, or `clean_point` is unknown, `PRECAUTIONARY_HOLD` blocks false `L0_GREEN`. High/Very High People or Legal risk invokes `automotive-risk-assessment-v3` (PSCR Gate).
3. **D2 Characterization & Vision Guardrails:** `8d-stats-and-msa` checks `Cg/Cgk >= 1.33`, `%GRR`, or Cohen's Kappa (`>= 0.75`) first. For photos, microsections, or GD&T drawings, `8d-multimodal-vision-inspector` generates lossless 2x2 crops and splits objective `VISUAL_OBSERVATION` (`VERIFIED`) from testable `DERIVED_HYPOTHESIS`.
4. **D3 Containment & Quality Alert:** Verifies closed inventory balance (`suspect == sorted_ok + sorted_nok + scrap_or_rework`), clean-point marking, and shopfloor OK/NOK photo **Quality Alert** export (`qa_en`).
5. **D4 Root Cause Analysis:** Enforces 6M coverage (`>= 2` LOW/NONE triggers Gap Alert), strictly separates Occurrence (`RCO`) and Escape (`RCE`) chains with bottom-up reverse logic ("Because Why N, therefore Why N-1"), validates Good-vs-Bad statistical shifts, and renders Slate Mermaid diagrams.
6. **D5-D7 Engineering Closure:** Evaluates CQI-18 Poka-Yoke options, checks VDA Volume 2 PPA triggers, proves D6 quantitative stability (`c=0` Binomial/Hypergeometric or `Cpk`) before D3 exit, and updates PFMEA using **Action Priority (`H`/`M`/`L`)** plus **Control Plan 2024**.
7. **D8 Audit & Two-Sheet Excel Delivery:** Audits 12 VDA 8D columns (`Basic OK/NOK` + `Excellence %`), runs fresh-context VDA 6.3 P6/P7 + Frame-Lock review on critical claims, and exports clean 2-sheet English Excel workbooks (`8D Report` + `Attachments`).

---

## 5. Complete Component & File Reference

- **Prompts (`dist_librechat/01_prompts/`):**
  - `00_main_blame_the_process_system_prompt.md`: Main assistant prompt (`2,188` body tokens / `2,121` XML tokens `o200k_base`, prompt-cache static prefix).
  - `subagent_handoff_contracts.json`: Optional non-mandatory `Internal Spec RAG` contract (`share_files: false`).
- **File Search Knowledge Base (`dist_librechat/02_file_search_kb/`):**
  - `00_kb_navigation_index.json` + **20 clean-room English Markdown files** across Tier-1 operative playbooks (`14` docs) and Tier-2 standard reference guides (`6` docs), all chunk-audited (max section `1,093` chars, 0 warnings > `1,800`).
- **10 Modular LibreChat Skills (`dist_librechat/03_librechat_skills/`, 17 Deterministic Python Scripts):**
  1. `8d-case-core` (`case_kb_manager.py`, `intake_toc_and_context.py`, `slice_reader.py`, `verify_fidelity.py`, `kb_index.json`, `tool_routing_rules.yaml`)
  2. `8d-initial-escalation-evaluation` (`escalation_evaluator.py`, `escalation_rules.yaml`)
  3. `8d-multimodal-vision-inspector` (`image_prep.py`, `vision_evidence_ingestor.py`)
  4. `8d-rca-ishikawa-5why` (`mermaid_8d.py`, `rca_validator.py`)
  5. `8d-stats-and-msa` (`stats_8d.py`)
  6. `8d-fmea-cp-ppf-advisor` (`fmea_ap_engine.py`)
  7. `8d-report-auditor-and-scorer` (`audit_8d_report.py`, `vda_8d_assessment_rubric.json`)
  8. `8d-vda63-process-auditor` (`vda63_scorer.py`)
  9. `8d-vda-aiag-excel-suite` (`export_8d_suite.py`, `template_registry.json`, 4 English VDA/AIAG templates)
  10. `automotive-risk-assessment-v3` (`risk_excel_generator_v3_1.py`, `run_risk_agent.py`, `risk_input_schema_v3.json`, `Automotive_Risk_Assessment_Template_EN.xlsx`)
- **Validation, Evaluations & Executive Briefing (`dist_librechat/04_evals_and_setup/` & `05_management_presentation/`):**
  - [`test_end_to_end.py`](dist_librechat/04_evals_and_setup/tests/test_end_to_end.py), [`EVAL_REPORT.md`](dist_librechat/04_evals_and_setup/EVAL_REPORT.md), [`librechat_setup_guide.yaml`](dist_librechat/04_evals_and_setup/librechat_setup_guide.yaml), [`DEPLOYMENT_CHECKLIST.md`](dist_librechat/04_evals_and_setup/DEPLOYMENT_CHECKLIST.md), and [`blame_the_process_management_deck_en.json`](dist_librechat/05_management_presentation/blame_the_process_management_deck_en.json).

---

*Licensed under the MIT License — Copyright (c) 2026 David Oertel.*

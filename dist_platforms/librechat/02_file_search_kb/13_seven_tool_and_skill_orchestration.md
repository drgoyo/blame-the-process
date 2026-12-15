---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "LibreChat >= v0.8.8 / v0.8.9+"
  - "agentskills.io"
  - "IATF 16949:2016"
  - "TISAX / OWASP LLM 2026"
retrieval_tags:
  - seven-tool-matrix
  - eleven-skills
  - spec-research-subagent
  - rag-tier-strategy
  - agentskills-io
---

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

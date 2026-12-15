---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "LibreChat >= v0.8.8 / v0.8.9+"
  - "IATF 16949:2016"
  - "TISAX / OWASP LLM 2026"
retrieval_tags:
  - seven-tool-matrix
  - ten-skills
  - companion-skills
  - internal-spec-rag
  - rag-tier-strategy
---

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

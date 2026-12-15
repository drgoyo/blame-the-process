---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "IATF 16949:2016"
  - "AIAG CQI-20"
  - "VDA Field Failure Analysis (NTF)"
  - "OWASP LLM01:2026"
retrieval_tags:
  - ishikawa
  - 5-why
  - mermaid
  - vision
  - observations-vs-hypotheses
---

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

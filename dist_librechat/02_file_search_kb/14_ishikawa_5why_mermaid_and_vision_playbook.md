---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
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

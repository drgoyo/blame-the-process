---
name: 8d-multimodal-vision-inspector
version: 1.2.0
author: David Oertel
license: MIT
description: Multimodal defect photo, microsection, GD&T drawing & plot inspector
  with lossless 2x2 crops, unreadable flags, and strict VISUAL_OBSERVATION vs. DERIVED_HYPOTHESIS
  separation.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: vision
    purpose: Inspect defect images, microsections, schematics, and crops visually.
  - tool: execute_code
    purpose: Run image_prep.py and vision_evidence_ingestor.py to persist validated
      findings.
  optional:
  - tool: artifacts
    purpose: Render extracted schematic/escape-point Mermaid diagrams interactively.
standards_mapped:
- VDA Field Failure Analysis
- AIAG CQI-20
- OWASP LLM01:2026
---

# Skill: 8d-multimodal-vision-inspector

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Field Failure Analysis, AIAG CQI-20, OWASP LLM01:2026

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `vision` | Required | Inspect defect images, microsections, schematics, and crops visually. |
| `execute_code` | Required | Run image_prep.py and vision_evidence_ingestor.py to persist validated findings. |
| `artifacts` | Optional | Render extracted schematic/escape-point Mermaid diagrams interactively. |

## When to Use
Trigger whenever the user uploads damage photos, metallography cross-sections, engineering drawings (GD&T), process schematics, or measurement plots.

## Required Execution Checklist
- [ ] Classify modality (`DAMAGE_PHOTO`, `METALLOGRAPHY_MICROSECTION`, `TECH_DRAWING_GDT`, `SCHEMATIC_PROCESS_FLOW`, `MEASUREMENT_PLOT`).
- [ ] Generate lossless 2x2 quadrant crops via `image_prep.py` for dense drawings or PDF pages instead of guessing small text.
- [ ] Mark illegible regions strictly as `[UNREADABLE - MANUAL INSPECTION REQUIRED]`.
- [ ] Separate objective `VISUAL_OBSERVATION` (`VERIFIED`) from causal `DERIVED_HYPOTHESIS` (`HYPOTHESIS` + `derived_from_ev_ids` + `verification_required`).

## Workflow
1. Register visual artifact in manifest via `register_visual_source(master, path)`.
2. For high-resolution files, create lossless quadrant crops using `generate_lossless_quadrant_crops()` or `render_pdf_page_and_crop()`.
3. Persist objective observations via `add_vision_evidence(..., evidence_kind='VISUAL_OBSERVATION')`.
4. Persist testable hypotheses linked via `derived_from_ev_ids`; render schematic graphs with `render_diagram_graph_mermaid()`.

## Hard Constraints
- **MUST** NEVER alter or regeneratively edit original engineering photos or drawings.
- **MUST** NEVER store `DERIVED_HYPOTHESIS` with status `VERIFIED`.
- **MUST** NEVER include speculative causal assertions inside `VISUAL_OBSERVATION`.

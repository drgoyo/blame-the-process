---
name: 8d-rca-ishikawa-5why
version: 1.2.0
author: David Oertel
license: MIT
description: D4 root cause validator for 6M Ishikawa governance, Kepner-Tregoe IS/IS-NOT
  distinctions, separate RCO/RCE 3-Legged 5-Why reverse-logic checks, and Slate Mermaid
  RCA/FTA diagrams.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run rca_validator.py and mermaid_8d.py for deterministic RCA and diagram
      checks.
  optional:
  - tool: artifacts
    purpose: Render validated Ishikawa 6M + 5-Why Hybrid or FTA Mermaid diagrams.
  - tool: rethink-context
    purpose: Optional companion skill ONLY on D4 dead-ends or Frame-Lock suspicion.
standards_mapped:
- IATF 16949:2016 (10.2.3)
- AIAG CQI-20
- VDA Volume 8D
---

# Skill: 8d-rca-ishikawa-5why

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** IATF 16949:2016 (10.2.3), AIAG CQI-20, VDA Volume 8D

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run rca_validator.py and mermaid_8d.py for deterministic RCA and diagram checks. |
| `artifacts` | Optional | Render validated Ishikawa 6M + 5-Why Hybrid or FTA Mermaid diagrams. |
| `rethink-context` | Optional | Optional companion skill ONLY on D4 dead-ends or Frame-Lock suspicion. |

## When to Use
Trigger during D2 IS/IS-NOT structuring and D4 root cause modeling to verify 6M coverage, reverse-logic causation, and Mermaid output.

## Required Execution Checklist
- [ ] Confirm KT IS/IS-NOT captures Distinctions and Changes across What, Where, When, and Extent.
- [ ] Verify 6M coverage levels (`HIGH`/`MEDIUM`/`LOW`/`NONE`) and surface Gap Alert when >= 2 branches are LOW/NONE.
- [ ] Maintain strictly separate chains for Occurrence (RCO) and Non-Detection/Escape (RCE).
- [ ] Execute `run_5why_reverse_test()` and clamp Mermaid node labels <= 44 characters.

## Workflow
1. Build 6M dictionary across `Man`, `Machine`, `Method`, `Material`, `Measurement`, `Milieu`.
2. Run `validate_rca_package(ishikawa_6m, rco_chain, rce_chain, kt_rows)` to verify separation and reverse logic.
3. Render `render_ishikawa_5why_hybrid()` or `render_fta()` in clean Slate styling for Artifact display.

## Hard Constraints
- **MUST** NEVER merge RCO and RCE into one generic 5-Why chain.
- **MUST** NEVER stop a 5-Why chain below depth 3 or treat operator error as a root cause without systemic cause.

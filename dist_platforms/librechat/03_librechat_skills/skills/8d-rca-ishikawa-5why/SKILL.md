---
name: 8d-rca-ishikawa-5why
version: 1.5.0
author: drgoyo
license: MIT
description: D4 6M Ishikawa, KT IS/IS-NOT, RCO/RCE 5-Why reverse logic, FB Y/N/? check,
  15m Gemba tests & native Fishbone PNG fallback. Do not use for SPC or Excel exports.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Run rca_validator.py and mermaid_8d.py for deterministic RCA, FB Y/N/?
      mapping, 15-min co-creation, and native Fishbone PNGs.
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
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** IATF 16949:2016 (10.2.3), AIAG CQI-20, VDA Volume 8D

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Run rca_validator.py and mermaid_8d.py for deterministic RCA, FB Y/N/? mapping, 15-min co-creation, and native Fishbone PNGs. |
| `artifacts` | Optional | Render validated Ishikawa 6M + 5-Why Hybrid or FTA Mermaid diagrams. |
| `rethink-context` | Optional | Optional companion skill ONLY on D4 dead-ends or Frame-Lock suspicion. |

## When to Use
Trigger during D2 IS/IS-NOT structuring and D4 root cause modeling to co-create 15-min shopfloor exclusion tests, validate 6M + RCO/RCE/Systemic 5-Why chains, map Fishbone Y/N/? checks, and render Mermaid or `< 800 KiB` native PNG diagrams.

## Required Execution Checklist
- [ ] Co-create 2-3 contrasting physical/systemic hypotheses paired with concrete 15-minute shopfloor exclusion tests (`build_d4_cocreation_hypotheses()`), preserving ruled-out paths as `REJECTED_BY_DATA`.
- [ ] Verify 6M coverage (`>= 2` LOW/NONE -> Gap Alert), KT IS/IS-NOT distinctions, strictly separate Occurrence (RCO) & Non-Detection/Escape (RCE) chains, and Escape-Point Control Plan / test-step binding (`validate_escape_point_cp_binding()`).
- [ ] Map Fishbone check strictly via `map_cause_to_fb_check()`: `Y` ONLY on `CONFIRMED_BY_TEST` with valid `test_evidence_refs`, `N` on `REJECTED_BY_DATA`, `?` otherwise (`build_verbal_test_partner_bridge()` when a QE reports a verbal trial without a PDF yet).
- [ ] Render `render_ishikawa_5why_hybrid()` (`<= 44`-char labels) and auto-generate `< 800 KiB` `_v01_<sha8>.png` via `render_fishbone_with_local_fallback()` for Sheet-2 Excel embedding.

## Workflow
1. Solicit the QE's Gemba observation and generate 2-3 contrasting D4 hypotheses + 15-min shopfloor exclusion tests via `build_d4_cocreation_hypotheses()`.
2. Run `validate_rca_package(ishikawa_6m, rco_chain, rce_chain, kt_rows)` and `validate_escape_point_cp_binding(escape_text)`.
3. Map branch statuses with `map_cause_to_fb_check()` (using `build_verbal_test_partner_bridge()` for verbal trials) and render Mermaid + local `< 800 KiB` Matplotlib Fishbone PNG via `render_fishbone_with_local_fallback()`.

## Hard Constraints
- **MUST** NEVER merge RCO and RCE into one generic 5-Why chain or output `FB = 'Y'` without empirical `CONFIRMED_BY_TEST` + `test_evidence_refs`.
- **MUST** NEVER stop a 5-Why chain below depth 3 or treat operator error as a root cause without systemic cause.

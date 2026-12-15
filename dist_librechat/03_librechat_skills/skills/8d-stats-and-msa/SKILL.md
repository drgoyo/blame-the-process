---
name: 8d-stats-and-msa
version: 1.2.0
author: David Oertel
license: MIT
description: 'Zero-LLM-Math automotive statistics: MSA Type 1 (Cg/Cgk), VDA 5 Gage
  R&R, Cohen''s Kappa, SPC (Cp/Cpk) + Shapiro-Wilk, Welch/MWU/Fisher/FDR, and c=0
  Binomial/Hypergeometric plans.'
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Execute stats_8d.py calculations inside /mnt/data (Zero-LLM-Math).
  optional:
  - tool: calculator
    purpose: Use Calculator instead of Python for trivial L1 PPM, scrap %, or day-delta
      arithmetic.
  - tool: wolfram
    purpose: Independent cross-check of symbolic distributions using strictly anonymized
      numeric inputs.
standards_mapped:
- VDA Volume 5 (2021)
- AIAG MSA 4th Ed.
- AIAG-VDA SPC (2026)
- IATF 16949 SI 20
---

# Skill: 8d-stats-and-msa

## Runtime & Tool Context
- **Author:** `David Oertel` | **License:** `MIT` | **Version:** `1.2.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** VDA Volume 5 (2021), AIAG MSA 4th Ed., AIAG-VDA SPC (2026), IATF 16949 SI 20

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Execute stats_8d.py calculations inside /mnt/data (Zero-LLM-Math). |
| `calculator` | Optional | Use Calculator instead of Python for trivial L1 PPM, scrap %, or day-delta arithmetic. |
| `wolfram` | Optional | Independent cross-check of symbolic distributions using strictly anonymized numeric inputs. |

## When to Use
Trigger during D2 measurement capability validation, D4 Good-vs-Bad comparison / multi-factor hypothesis screening, or D6 effectiveness and c=0 sampling proof.

## Required Execution Checklist
- [ ] Validate measurement capability (`msa_type1_cg_cgk`, `msa_vda5_gage_rr`, or `cohens_kappa >= 0.75`) BEFORE interpreting defect statistics.
- [ ] Check normality (`shapiro_p >= 0.05`) before relying solely on Cp/Cpk or parametric t-tests.
- [ ] Apply Benjamini-Hochberg FDR correction (`benjamini_hochberg_fdr`) when testing multiple D4 hypotheses.
- [ ] Verify D6 zero-defect sample plans via `c0_sample_size_binomial` or `c0_sample_size_hypergeometric`.

## Workflow
1. Load validated dataset from `/mnt/data` (or clean numeric arrays provided by user).
2. Call relevant `stats_8d.py` functions without performing mental or inline LLM arithmetic.
3. Store rounded quantitative summary metrics back into `/mnt/data/case_kb_master.json` with source reference.

## Hard Constraints
- **MUST** NEVER estimate p-values, Cpk, Kappa, or c=0 sample sizes mentally (Zero-LLM-Math).
- **MUST** NEVER transmit part numbers, customer names, or raw confidential CSVs to Wolfram.

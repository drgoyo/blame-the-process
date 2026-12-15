---
name: 8d-stats-and-msa
version: 1.5.0
author: drgoyo
license: MIT
description: Minitab-equivalent 14-dist ID, 3P guard, Rule-1 Sixpack, 2026 SPC (.G/.Z/Cwk),
  Crossed ANOVA Gage R&R, VDA 5 & c=0 plans. Do not use for qualitative 5-Why text.
min_librechat_version: v0.8.8
recommended_librechat_version: v0.8.9
librechat_features_required:
- Agent Skills (SKILL.md, >= v0.8.6)
- Self-hosted Code Interpreter / ClickHouse (>= v0.8.7)
- Stateful Code Sessions - Conversation Workspace (>= v0.8.8)
tools_in_context:
  required:
  - tool: execute_code
    purpose: Execute stats_8d.py, spc_minitab_engine.py, capability_sixpack_plot.py,
      msa_anova.py, and spc_msa_interpreter.py in /mnt/data.
  optional:
  - tool: calculator
    purpose: Use Calculator instead of Python for trivial L1 PPM (denominator > 0),
      scrap %, or day-delta arithmetic.
  - tool: wolfram
    purpose: Independent cross-check of symbolic distributions using strictly anonymized
      numeric inputs.
standards_mapped:
- AIAG-VDA SPC (July 2026)
- ISO 22514-2 / 22514-7
- VDA Volume 5 (2021)
- AIAG MSA 4th Ed.
---

# Skill: 8d-stats-and-msa

## Runtime & Tool Context
- **Author:** `drgoyo` | **License:** `MIT` | **Version:** `1.5.0`
- **Platform Standard:** `agentskills.io` (LibreChat `v0.8.8+`, Gemini Skills, OpenAI Skills/Projects/Codex, Claude Skills/Code, Open WebUI `>= v0.12.0`)
- **Standards Mapped:** AIAG-VDA SPC (July 2026), ISO 22514-2 / 22514-7, VDA Volume 5 (2021), AIAG MSA 4th Ed.

| Tool / Companion | Requirement | Role in Skill |
| :--- | :--- | :--- |
| `execute_code` | Required | Execute stats_8d.py, spc_minitab_engine.py, capability_sixpack_plot.py, msa_anova.py, and spc_msa_interpreter.py in /mnt/data. |
| `calculator` | Optional | Use Calculator instead of Python for trivial L1 PPM (denominator > 0), scrap %, or day-delta arithmetic. |
| `wolfram` | Optional | Independent cross-check of symbolic distributions using strictly anonymized numeric inputs. |

## When to Use
Trigger during D2 measurement validation (Type 1 Cg/Cgk, Crossed 2-Way ANOVA Gage R&R, VDA 5 Q_MS/Q_MP, Kappa), D4 Good-vs-Bad / 14-distribution ID / Capability Sixpack analysis, or D6 effectiveness and c=0 sampling proof.

## Required Execution Checklist
- [ ] Validate measurement capability (`msa_gage_rr_anova` with `alpha=0.25` pooling & `xbar_pct_outside_limits >= 50%` anti-trap, `msa_type1_cg_cgk`, `vda5_uncertainty_budget`, or `cohens_kappa` / `fleiss_kappa`) BEFORE interpreting process capability.
- [ ] Run `identify_distributions_14()` (3P boundary degeneracy guard -> automatic 2P/Johnson fallback) and `capability_sixpack_analysis(..., alarm_profile='standard_rule1')` (`ddof=1`, Rules 2-8 as non-blocking `diagnostic_hints[]` against alert fatigue).
- [ ] Interpret via `interpret_capability_sixpack()` (`references/capability_sixpack_interpretation_kb.md`), reporting classical `Cp/Cpk`/`Pp/Ppk` alongside `aiag_vda_2026_view` (`.G` ISO 22514-2 vs. `.Z` Z-score + `Cwk`), and export `< 800 KiB` `_v01_<sha8>.png` Sixpack plots.
- [ ] Verify D6 zero-defect sample plans via `c0_sample_size_binomial` or `c0_sample_size_hypergeometric` and guard rates with `compute_verified_rate_or_ppm()` (`denominator <= 0 -> MISSING`).

## Workflow
1. Load validated dataset from `/mnt/data` (zero runtime `pip install`; pure `numpy`/`scipy`/`pandas`/`matplotlib`).
2. Execute `msa_gage_rr_anova()` + `interpret_gage_rr()` or `capability_sixpack_analysis()` + `plot_capability_sixpack()` + `interpret_capability_sixpack()`.
3. Persist rounded metrics and `< 800 KiB` collision-free `_v01_<sha8>.png` chart paths into `case_kb_master.json` for Sheet-2 Excel embedding.

## Hard Constraints
- **MUST** NEVER estimate p-values, Cpk/Ppk/Cwk, Gage R&R, or c=0 sample sizes mentally (Zero-LLM-Math) or use `ddof=0` on sample standard deviations.
- **MUST** NEVER report normal `Cp/Cpk` on untransformed non-normal distributions or misread an MSA Xbar chart with points outside limits as 'out of control'.
- **MUST** NEVER transmit part numbers, customer names, or raw confidential CSVs to Wolfram.

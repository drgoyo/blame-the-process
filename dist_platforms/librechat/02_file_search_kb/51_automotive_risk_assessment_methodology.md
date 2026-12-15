---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "ISO 31000"
  - "VDA PSCR"
  - "AIAG-VDA FMEA 2019 (FMEA_ORDINAL_ONLY)"
retrieval_tags:
  - risk-assessment
  - 4-modules
  - 5x5-matrix
  - wilson-lower-bound
  - containment-balance
---

# 4-Module Automotive Risk Assessment Methodology (ISO 31000 & VDA PSCR)

## Four Independent Modules (No Quantity Lock on Modules 1 & 2)
The `automotive-risk-assessment-v3` engine integrates cleanly into D0, D2, D3, and D5 without blocking early analysis when lot quantities are unknown:
1. Module 1 — `general_risk` (5x5 Matrix, works WITHOUT quantities/N0): Evaluates Probability (1-5) x Severity (1-5) across 4 dimensions: People, Product Function, Customer Production, and Legal-Compliance. Risk bands: 1-4 `LOW`, 5-9 `MEDIUM`, 10-15 `HIGH`, 16-25 `VERY_HIGH`.
2. Module 2 — `probability` (Conditional Probability Chains, works WITHOUT N0): Multiplies validated observed rates where detection efficiency `eta` enters once as escape rate `(1 - eta)`. GUARDRAIL: FMEA S/O/D scores (1-10) are ordinal ranks only (`FMEA_ORDINAL_ONLY`) and NEVER valid probabilities.

## Module 3 (Containment Mass Balance) & Module 4 (Wilson Detection Model)
3. Module 3 — `containment` (Disjoint Inventory Balance): Active when suspect population N0 and disjoint inventory nodes are provided. Overcount (`accounted > N0`) raises a hard error. Blocked/quarantined stock remains suspect until `verified=true` with a valid disposition reference. Unallocated arithmetic remainder is flagged for investigation, NOT assumed to be field exposure.
4. Module 4 — `detection_model` (Cohort Cascade with 95% Wilson Lower Bound): Inspection stations receive detection credit `eta_used` ONLY when `validated=true`, `representative=true`, `conditional_validated=true`, and challenge-trial counts `(k, n)` exist. Effective credit is capped at `min(eta_claim, one_sided_95pct_wilson_lower(k, n))` — even 100/100 trials yield ~0.973, never 1.00.

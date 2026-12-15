---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "AIAG-VDA SPC (July 2026)"
  - "ISO 22514-2"
  - "ISO 22514-7 / VDA Volume 5"
  - "AIAG MSA 4th Ed."
retrieval_tags:
  - capability-sixpack
  - distribution-id
  - nelson-rules
  - spc-2026
  - gage-rr-anova
  - cwk
---

# Minitab-Equivalent Capability Sixpack, 14-Distribution ID & Crossed Gage R&R Guide

## Exact Sigma Estimators, 14-Distribution MLE ID & 3P Boundary Guard
`8d-stats-and-msa` (`spc_minitab_engine.py`) replicates industry-standard / Minitab capability mathematics using pure `numpy`/`scipy`/`matplotlib` (`ddof=1` across 100% of sample SD calculations):
- Within & Between/Within Sigma: Exact AIAG/Minitab constants `n=2..25` + exact gamma `c4(df+1)`; `average_mr`, `median_mr`, `mssd` (`n=1`); `pooled_sd`, `rbar`, `sbar` (`n>1`); plus Between/Within variance decomposition (`sigma_total = sqrt(sigma_within^2 + sigma_between^2)`).
- 14-Distribution ID & Transformations: Fits Normal, Lognormal (2P/3P), Exponential (1P/2P), Weibull (2P/3P), Gamma (2P/3P), Logistic, Loglogistic (2P/3P), Smallest/Largest Extreme Value + Box-Cox and Chou (1998) Johnson (`SU/SB/SL`).
- 3P MLE Degenerate Boundary Guard: Rejects boundary-hugging 3P fits (`loc -> min(x)` or extreme shape explosion -> `DEGENERATE_BOUNDARY_REJECTED`) and falls back automatically to stable 2P / Johnson models so `Ppk` is never `NaN` or `Inf`.

## Anti-Alert-Fatigue Special Causes & 2026 Harmonized SPC Reading (.G / .Z / Cwk)
- Anti-Alert-Fatigue Default (`alarm_profile='standard_rule1'`): Applying all 8 Nelson rules simultaneously on auto-correlated shopfloor streams inflates false alarms. By default, only Rule 1 (`> 3 sigma`) sets `PROVISIONAL_UNSTABLE_PROCESS`; hits on Rules 2-8 (including Test 7 hugging-centerline stratification anti-trap and Test 8 bimodal mixture hint) surface calmly in non-blocking `diagnostic_hints[]` (`'aiag_core'` Rules 1-3 and `'full_nelson_8'` remain selectable).
- Harmonized 2026 SPC & ISO 22514-2 Framing (`spc_msa_interpreter.py`): Reports classical `Cp/Cpk` and `Pp/Ppk` (95% CIs, Observed/Expected PPM) alongside `aiag_vda_2026_view` highlighting Overall capability with explicit method suffix (`.G` ISO 22514-2 quantile `0.135%/99.865%` vs. `.Z` equivalent normal score) and `Cwk` as internal short-term/centering diagnostic. Untransformed non-normal streams never fabricate normal `Cp/Cpk`.

## Crossed 2-Way ANOVA Gage R&R, VDA 5 & Anti-Trap Interpretation
`msa_anova.py` executes balanced Crossed 2-Way ANOVA Gage R&R (`Part`, `Operator`, `Part*Operator`, `Repeatability`):
- Interaction Pooling: Pools `Part*Operator` into Equipment Repeatability automatically when `p_interaction >= 0.25` (matching Minitab's `alpha_to_remove = 0.25`), reporting `%Contribution` (variance: `<1%` capable, `1-9%` conditional, `>9%` unacceptable), `%StudyVar` & `%Tolerance` (`6*SD`: `<10%`, `10-30%`, `>30%`), and truncated AIAG `ndc >= 5`.
- Xbar Chart Discrimination Anti-Trap: Unlike process SPC charts, an MSA Xbar chart is GOOD only when **`>= 50%` of part averages fall OUTSIDE the Repeatability UCL/LCL** (`xbar_pct_outside_limits >= 50%`), proving the gauge distinguishes part-to-part variation above measurement noise.

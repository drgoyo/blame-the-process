---
author: "drgoyo"
license: "MIT"
skill_ref: "8d-stats-and-msa"
standards:
  - "AIAG MSA 4th Ed."
  - "ISO 22514-7 / VDA Volume 5"
  - "Minitab Crossed Gage R&R (2-Way ANOVA)"
---

# Crossed Gage R&R (ANOVA), VDA 5 & Attribute MSA Interpretation KB

## 1. Variance Contribution vs. Study Variation (`%Contribution` != `%StudyVar`!)
Never apply the `10% / 30%` AIAG Study-Variation thresholds to `%Contribution`!
- **`%Contribution` (Variance `sigma^2` basis):** `< 1%` Capable (`OK_CAPABLE`), `1% to 9%` Conditional (`CONDITIONAL`), `> 9%` Unacceptable (`NOK_NOT_CAPABLE`).
- **`%StudyVar` & `%Tolerance` (`6 * sigma` width basis):** `< 10%` Capable (`OK_CAPABLE`), `10% to 30%` Conditional (`CONDITIONAL`), `> 30%` Unacceptable (`NOK_NOT_CAPABLE`).
- **Number of Distinct Categories (`ndc`, truncated integer):** `ndc = floor(1.41 * sigma_part / sigma_grr)` -> `ndc >= 5` required for variable SPC; `ndc < 2` reduces the gauge to noisy pass/fail sorting.

## 2. The Xbar Chart Anti-Trap (`>= 50%` OUTSIDE Control Limits is GOOD!)
In a Gage R&R 6-Panel report, the control limits on the **Xbar Chart by Operator** are derived from **Repeatability noise**, NOT part variation:
- **Anti-Trap Rule:** At least **`50%` of part averages MUST fall OUTSIDE UCL/LCL** (`xbar_pct_outside_limits >= 50%`)! If almost all points stay inside the limits, measurement noise swamps part-to-part differences.
- Conversely, on the **R Chart by Operator**, points SHOULD remain **INSIDE** UCL/LCL (`outside_count == 0`), confirming consistent repeatability across operators and parts.

## 3. Interaction Pooling, `%StudyVar` vs. `%Tolerance` Divergence & Shopfloor Fixes
- **ANOVA Interaction Pooling:** When `p(Part*Operator) > 0.25`, interaction is pooled into Equipment Repeatability (`interaction_pooled = True`). When `p <= 0.05`, operators measure different part shapes inconsistently -> add a positive Poka-Yoke locating stop on the gauge fixture.
- **`%Tolerance < 10%` while `%StudyVar > 30%` (`SORTING_ONLY_CONDITIONAL_SPC_NOK`):** The gauge is precise enough against print tolerance for 100% D3 sorting, because production spread is super-tight relative to tolerance — but too coarse to track real-time SPC shifts (`ndc` low).
- **Equipment (`EV > AV`) vs. Appraiser (`AV > EV`):** High `EV` points to resolution (`<= 5%` tolerance), clamping, wear, or vibration; high `AV` points to seating method, measurement-location marking, or fixture ergonomics.

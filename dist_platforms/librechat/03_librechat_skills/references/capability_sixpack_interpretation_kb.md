---
author: "drgoyo"
license: "MIT"
skill_ref: "8d-stats-and-msa"
standards:
  - "AIAG-VDA SPC (July 2026)"
  - "ISO 22514-2"
  - "Minitab Capability Sixpack & Individual Distribution ID"
---

# Capability Sixpack & 14-Distribution Identification Interpretation KB

## 1. Mandatory 3-Step Reading Order (Never Jump Straight to Cpk!)
1. **Step 1 — Process Stability & Distribution Plausibility:**
   - Inspect the Location (`I` / `Xbar`) and Dispersion (`MR` / `R` / `S`) charts first. If `process_in_control == False` (`PROVISIONAL_UNSTABLE_PROCESS`), capability indices are strictly provisional because the underlying distribution is shifting over time.
   - Check Anderson-Darling goodness-of-fit (`p > 0.05` plausible; `p <= 0.05` rejected). Never cite normal `Cp`/`Cpk` on a skewed or bounded physical characteristic (e.g., radial runout, flatness, leakage rate, tensile burst) when normality is rejected.
   - Sample-size power guardrails: `n < 30` has low AD power to detect skewness (`LOW_POWER_SMALL_SAMPLE`); `n > 500` flags practically negligible deviations (`OVERSENSITIVE_LARGE_SAMPLE` -> verify visually on the Benard median-rank Probability Plot).
2. **Step 2 — Anti-Alert-Fatigue Special-Cause Profiles (`alarm_profile`):**
   - `standard_rule1` (default): Only Rule 1 (`> 3 sigma`) marks the process unstable; Rules 2-8 appear calmly in `diagnostic_hints[]` so auto-correlated manufacturing streams do not trigger false-alarm fatigue.
   - **Rule 7 Stratification Anti-Trap (`15 points within +-1 sigma`):** This is **NOT** an exceptionally tight process! It signals improper subgrouping where multiple distinct streams (e.g., all 4 mold cavities in every subgroup) inflate `sigma_within` and push control limits artificially wide.
   - **Rule 8 Mixture (`8 points outside +-1 sigma on both sides`):** Signals two unseparated process streams (two machines, two supplier lots, two tool nests).
3. **Step 3 — 4-Quadrant Verdict, Diagnostic Ratios & AIAG-VDA SPC (July 2026) View:**
   - `Q1_STABLE_CAPABLE`, `Q2_UNSTABLE_CAPABLE` (remove special causes in D4!), `Q3_STABLE_INCAPABLE` (improve centering or system spread), `Q4_UNSTABLE_INCAPABLE` (maintain D3 containment).
   - `Cp >> Cpk`: Mean centering offset — fastest D5 adjustment leverage.
   - `Cpk >> Ppk`: High between-subgroup drift/setup variation (`ISO 22514-2 Model C1-C4` -> run `mode='between_within'`).
   - **2026 SPC Framing:** Report Overall capability with explicit method suffix (`.G` ISO 22514-2 quantile `0.135%/99.865%` vs. `.Z` equivalent Z-score) alongside `Cwk` (`= Cpk`) as internal short-term/centering diagnostic, and verify the **95% lower confidence bound** when `n < 125`.

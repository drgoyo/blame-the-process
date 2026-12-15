---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "IATF 16949:2016+SI20"
  - "VDA Volume 4 (8D)"
  - "AIAG CQI-20"
  - "AIAG-VDA SPC (2026)"
  - "ISO 22514-2"
retrieval_tags:
  - tool-catalog
  - d0-to-d8
  - msa-anova
  - capability-sixpack
  - spc-2026
  - poka-yoke
---

# D0-D8 Automotive Method Catalog & Quality Gate Criteria

## D0 to D3: Preparation, Team, Problem Definition & Containment
- D0 (Preparation): Run Pre-8D triage, emergency response actions (ERA), and 4-level escalation (`8d-initial-escalation-evaluation`).
- D1 (Team): Assign cross-functional roles (Champion, Team Lead, Manufacturing, Process Engineering, Quality, Metrology/Logistics).
- D2 (Problem Description): Build factual 5W2H and Kepner-Tregoe IS/IS-NOT (Distinctions & Changes). Validate measurement capability FIRST via Crossed 2-Way ANOVA Gage R&R (`alpha=0.25` pooling, `xbar_pct_outside_limits >= 50%`), Type 1 (`Cg/Cgk >= 1.33`), ISO 22514-7 / VDA 5 (`%Q_MS/%Q_MP`), or Attribute Agreement Kappa (`>= 0.75`).
- D3 (Containment): Account for 100% of suspect population N0 across Plant -> Warehouse -> In-Transit -> Customer Plant -> Consignment -> Field in strict past tense, with verified physical clean-point part/label marking and IATF 8.7.1.5 rework review.

## D4: Co-Creation, 14-Distribution Capability Sixpack & SPC 2026 Calibration
- D4 Qualitative & Co-Creation: Rate all 6M branches (`HIGH`/`MEDIUM`/`LOW`/`NONE`), keep RCO and RCE chains strictly separate, and avoid single instant 'Beautiful 8D' guesses — co-create 2-3 contrasting hypotheses each paired with a 15-minute shopfloor exclusion test, preserving disproven paths as `REJECTED_BY_DATA`.
- D4 Statistical (`8d-stats-and-msa`): Fit 14 distributions (`ddof=1`, Stephens/bootstrap AD p-values, 3P-vs-2P LRT + 3P MLE degenerate boundary guard falling back to 2P/Johnson) + Box-Cox & Johnson (`SU/SB/SL`). Default `alarm_profile='standard_rule1'` prevents alert fatigue (only Rule 1 `>3 sigma` flags instability; Rules 2-8 surface as calm `diagnostic_hints`). Report classical `Cp/Cpk/Pp/Ppk` alongside harmonized 2026 SPC notation (`.G` ISO 22514-2 quantile vs. `.Z` Z-score + `Cwk` within/centering index) and `< 800 KiB` Sixpack PNGs.

## D5 to D8: Error-Proofing, Quantitative Validation, Systemic Prevention & Closure
- D5 (Permanent Corrective Actions): Map 1:1 to confirmed RCO/RCE using CQI-18 hierarchy (Elimination > Prevention > Automated Detection) + Red-Rabbit challenge parts, VDA 2 PPA / PPAP trigger review, and side-effect check.
- D6 (Validation): Block `PROPOSED` actions from D6 completion; require implementation evidence plus quantitative `c=0` Binomial/Hypergeometric or Sixpack capability proof before exiting D3.
- D7 & D8 (Prevention & Closure): Update PFMEA (`AIAG-VDA 2019 AP H/M/L`), Control Plan 2024 (with explicit `cp_reference`), and horizontal Read-Across across sister lines/plants; audit all 12 VDA 8D columns, export pure 2-sheet `.xlsx` + companion `Case_Backup_Handoff.md`, and obtain human sign-off.

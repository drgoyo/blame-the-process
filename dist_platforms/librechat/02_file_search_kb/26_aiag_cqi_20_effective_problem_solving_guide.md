---
author: "drgoyo"
license: "MIT"
tier: "TIER_2_FULL_STANDARD"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "AIAG CQI-20 Effective Problem Solving"
  - "Kepner-Tregoe"
retrieval_tags:
  - cqi-20
  - effective-problem-solving
  - 5-why
  - switch-on-off
  - data-collection
---

# AIAG CQI-20 Effective Problem Solving Operational Guide

## Fact-Driven Problem Isolation & Data Integrity
AIAG CQI-20 emphasizes structured team alignment, process-centric root cause verification, and disciplined tool progression:
- Observation at the Gemba: Inspect physical defect parts, witness the running operation, and compare good vs. suspect material streams directly on the shopfloor.
- Stratified Data Collection: Stratify defect rates by cavity, spindle, fixture, shift, raw material batch, and time window before launching multivariate statistical tools.
- Measurement First: Validate gauge repeatability and attribute agreement before interpreting process scatter.

## Switch-On / Switch-Off Causation Proof & Escape Thinking
- Causation vs. Correlation: A candidate factor identified in 6M/Is-Is-Not becomes `CONFIRMED_BY_TEST` ONLY when turning the factor ON reproduces the defect mechanism and turning it OFF eliminates it cleanly under controlled trials (`test_evidence_refs`).
- Dual Escape Lens: Every manufacturing or supplier problem-solving cycle must examine why the downstream Control Plan check failed (escape cause) alongside why the process created the defect (occurrence cause).

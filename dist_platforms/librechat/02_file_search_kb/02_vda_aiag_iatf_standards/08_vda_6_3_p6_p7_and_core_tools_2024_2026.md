---
author: "David Oertel"
license: "MIT"
source_status: "original_clean_room_summary"
last_audited: "2026-12-14"
standards:
  - "VDA 6.3:2023 (P6/P7)"
  - "AIAG-VDA FMEA (2019)"
  - "AIAG Control Plan (2024)"
  - "VDA Volume 2 PPA (2026)"
  - "AIAG-VDA SPC (2026)"
retrieval_tags:
  - vda-6-3
  - fmea-ap
  - control-plan-2024
  - vda-2-ppa
  - spc-2026
  - safe-warnings
---

# VDA 6.3:2023 (P6/P7) Process Audit & Core Tools (2019-2026)

## VDA 6.3:2023 P6/P7 Scoring & Asterisk (*) Downgrade Rules
The 8d-vda63-process-auditor skill scores Process Element P6 (Process Analysis/Production) and P7 (Customer Care/Satisfaction/Service) strictly on {0, 4, 6, 8, 10}:
- Base Grade: A (>= 90%), B (80% to < 90%), C (< 80%).
- Automatic Downgrade to B: Any (*) asterisk question scored 4, any non-(*) question scored 0, or any evaluated element score in [70%, 80%).
- Automatic Downgrade to C: Any (*) asterisk question scored 0, or any evaluated element score < 70%.
- Frame-Lock Protection: Always generate a 150-250 word steelman counter-argument and recommend an optional clean-chat cross-check on critical OEM reports or L3_RED cases.

## AIAG-VDA FMEA 2019 Action Priority, Control Plan 2024 & VDA 2 PPA 2026
- AIAG-VDA FMEA 2019: Use deterministic Action Priority (`H` / `M` / `L`) from `(S, O, D)` ranks in 1..10 via fmea_ap_engine.py — NEVER calculate obsolete RPN (`S x O x D`).
- AIAG Control Plan (1st Ed. 2024): D7 updates must document Poka-Yoke validation rows, Red-Rabbit frequency, Safe Launch containment (e.g., first 3 production lots post-PCA), Pass-Through Characteristics (PTC), and explicit reaction plans.
- VDA Volume 2 PPA (7th Ed. 2026) / AIAG PPAP: Any D5 material, design, tooling/cavity, process-parameter, or sub-supplier/site change triggers formal customer PPA/PPAP notification review (`PENDING_HUMAN_REVIEW`).
- SAFE Warnings (IEC 82079-1): Safety-critical shopfloor instructions follow Signal Word + Hazard Source + Consequence + Avoidance.

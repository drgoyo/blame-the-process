---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Volume 8D (2018)"
  - "IATF 16949:2016 (10.2.3, 10.2.4)"
  - "Strict Customer 8D Portal Standards"
retrieval_tags:
  - customer-sqe-wording
  - rejection-triggers
  - clock-1-interim
  - systemic-reframing
  - anti-ai-style
  - soft-nudge
---

# Customer SQE Wording Shield, Rejection Triggers & Anti-AI Engineering Style Guide

## Loyal Ghostwriter Role, Integrity Boundary & Zero False-Positive Blocks
`8d-customer-wording-and-audit-shield` (`scripts/wording_audit_shield.py`) refines Clock-1 interim updates, final 8D portal submissions, third-party inspection responses, and NTF replies into dry, audit-ready engineering English:
- Hard Truth Boundary: Never invent equipment, lab, Control Plan, or FMEA IDs; never lower FMEA Action Priority without a real technical measure; never extrapolate short-term capability as long-term validation; never output unverified self-audit scores.
- Zero False-Positive Blocks on QE References: References explicitly supplied by the Quality Engineer (`user_provided_refs`, e.g., `'Annex 3'`) are preserved in the draft and generate only a friendly `SOFT_NUDGE_UNLINKED_REF` hint. `BLOCKED_UNVERIFIED_CLAIM` fires strictly on AI-invented references absent from both `case_kb_master.json` and `user_provided_refs`, or on fabricated metrics.

## Customer SQE Rejection Triggers & Anti-AI Prose Hygiene
- High-Risk Portal Triggers Replaced Draft-First:
  * D4 Human-Error / Minimization: `'operator error'`, `'worker forgot'`, `'human error'`, `'isolated incident'`, `'sporadic'` (in D4), `'random anomaly'` -> reframe around physical mechanism + missing Poka-Yoke/interlock (marked `[HYPOTHESIS]` until confirmed) and exact `IS / IS-NOT` lot bounds.
  * D3 Tense & Scope Gaps: `'will be sorted'`, `'planned'`, missing transit/customer stock or physical clean-point part marking -> strict past tense + closed N0 balance.
  * D5 / D8 Triggers: standalone `'retraining'`/`'awareness'`, unsubstantiated `'NTF'`, or legal liability admissions (`'negligent'`, `'full liability'`, `'our fault'`).
- Anti-AI Style Hygiene: Strip chatbot filler (`'In this report'`, `'In conclusion'`, `'comprehensive'`, `'seamless'`, `'meticulously'`, `'holistic'`, `'robustly'`); use concise passive/process-subject sentences with real `EV-xxx` / `CP-xxx` identifiers.

## Honesty-Bound Systemic Reframing & Clock-1 Interim Template
- Shopfloor-to-System Translation (only when factual or explicitly tagged `[HYPOTHESIS]`):
  * `'Operator loaded part backwards'` -> `'Symmetric fixture nest lacked geometric Poka-Yoke locating pin, permitting 180-degree misorientation under production cycle conditions.'`
  * `'Inspection step was skipped'` -> `'Station lacked PLC cycle-complete interlock, allowing part transfer without automated gauge acknowledgment.'`
- Clock-1 Interim Frame (`build_clock1_interim_frame`): Outputs past-tense D3 stock balance + Clean Point marking, leading D4 `[HYPOTHESIS]`, real `REJECTED_BY_DATA` ruled-out paths (proving analytical rigor without faking closure), and dated lab/switch-on-off completion milestones (`[MISSING INPUT]` for open fields).

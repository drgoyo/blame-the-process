---
author: "drgoyo"
license: "MIT"
tier: "TIER_1_OPERATIVE"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Volume 8D (2018)"
  - "IATF 16949:2016 (10.2.3)"
  - "AIAG CQI-20"
retrieval_tags:
  - causal-evidence-status
  - claim-type
  - confirmed-by-test
  - rejected-by-data
  - overflow-900-chars
  - case-backup-handoff
---

# Causal Evidence Statuses, Fishbone Check Logic, Pure 2-Sheet Excel & Case Backup Handoff

## Separation of Observation, Source Statement, Hypothesis & Empirical Proof
Inside `case_kb_master.json`, evidence claims and D4 root-cause maturity are tracked separately:
- Evidence `claim_type`: `OBSERVATION` (measured/direct fact), `SOURCE_STATEMENT` (an email/person claims 'X caused it' — proves the statement occurred, NOT causal truth), `HYPOTHESIS` (unproven mechanism), `UNKNOWN`.
- D4 Cause Status (`register_d4_cause`): `REVIEW` (open hypothesis), `VERIFIED` (precondition documented, causal trial still pending), `CONFIRMED_BY_TEST` (requires resolvable `test_evidence_refs` from switch-on/off or lab proof), `REJECTED_BY_DATA` (disproven by counter-evidence — preserved in the ledger and Clock-1 interim 8Ds as ruled-out dead-ends).

## Action Status Gates, Fishbone Y/N/? Mapping & Verbal Test Partner Bridge
- Action Lifecycle (`D3/D5/D6/D7`): `PROPOSED -> REPORTED -> IMPLEMENTED -> VERIFIED`. Hard rule: `PROPOSED` ideas are blocked from exporting as completed D6 validations.
- Fishbone Check Mapping (`map_cause_to_fb_check`): `Y` strictly for `CONFIRMED_BY_TEST` with valid `test_evidence_refs`; `N` strictly for `REJECTED_BY_DATA`; `?` for all other states (`VERIFIED` alone never maps to `Y`).
- Supportive Partner Bridge (`build_verbal_test_partner_bridge`): When a QE verbally reports a successful shopfloor trial without an uploaded lab PDF yet, never block coldly — offer to log the verbal record with date/owner as `INP-xxx` or stage the branch as `VERIFIED (?)` with `[Lab report pending]`.

## Pure 2-Sheet English Excel Projection & Separate Case_Backup_Handoff.md
`export_8d_suite.py` guarantees external customer workbook purity while preserving 100% session resilience:
1. Dynamic Anchor & Overflow Protection: Verifies Sheet-1 field anchors before writing; texts `> 900` chars write an evidence-preserving summary on Sheet 1 (`8D Report`) and automatically place 100% unabridged `full_text` on Sheet 2 (`Attachments`), neutralizing formula-injection prefixes (`= + - @ \t \r`) and scaling PNGs `< 800 KiB`.
2. Pure Customer `.xlsx` + Companion Handoff (`export_case_backup_handoff`): Sheet 1 & Sheet 2 contain zero internal JSON markers (`customer_excel_pure: True`). Instead, a separate `<case_id>_Case_Backup_Handoff_v01_<sha8>.md` provides a 30s resumption card, Continue-in-Other-Agent summary, and SHA-256 JSON snapshot (with emergency fallback rehydration directly from pure `.xlsx` files).

---
author: "drgoyo"
license: "MIT"
tier: "TIER_2_FULL_STANDARD"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Standardized Complaint Process"
  - "VDA Volume 7 QDX"
retrieval_tags:
  - vda-complaint-process
  - vda-7-qdx
  - 1-to-n-split
  - standardized-process
  - response-slas
---

# VDA Standardized Complaint Process & VDA Volume 7 QDX Operational Summary

## Standardized Triage & Communication Interfaces
The VDA Standardized Complaint Process harmonizes supplier-customer exchanges through structured escalation gates and common milestones:
- Initial Evaluation Gate: Separate genuine product defects from logistics/administrative claims or No-Trouble-Found (NTF) returns using objective incoming inspection criteria.
- Structured Reporting Milestones: Align initial containment notice (typically 24h), verified containment status (within 3 working days), interim root-cause status (within 10 working days), and verified 8D closure.
- Standardized Status Codes: Mark unverified analytical hypotheses explicitly as `[PROVISIONAL]` rather than presenting tentative theories as final closure.

## VDA Volume 7 QDX Data Exchange & 1:n Defect Splitting
VDA Volume 7 (QDX - Quality Data Exchange) defines structured XML schemas for automated customer-supplier portal interoperability:
- 1:n Split Rule: When a single customer notification contains distinct, physically independent failure modes (e.g., dimensional burr plus packaging contamination), split into separate tracked 8D sub-cases so each RCO/RCE chain stays clean and auditable.
- XML Export Readiness: `case_kb_manager.py` generates clean `QDXCaseRecord` XML manifests linking case IDs, triage containers, and SHA-256 evidence records without exposing raw internal logs.

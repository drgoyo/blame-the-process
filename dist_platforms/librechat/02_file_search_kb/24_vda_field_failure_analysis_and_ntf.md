---
author: "drgoyo"
license: "MIT"
tier: "TIER_2_FULL_STANDARD"
source_status: "original_clean_room_summary"
last_audited: "2026-12-15"
standards:
  - "VDA Field Failure Analysis (2019)"
  - "IATF 16949 SI 20"
retrieval_tags:
  - field-failure
  - ntf
  - teardown
  - conditional-testing
  - weibull
---

# VDA Field Failure Analysis & No-Trouble-Found (NTF) Governance

## Structured Field Return Triage & Non-Destructive Preservation
Field returns require non-destructive evidence preservation before disassembly or functional stress testing:
- Chain of Custody: Log serial/date codes, vehicle mileage/time-in-service, mounting orientation, and macro photos immediately upon receipt.
- Test Sequence Discipline: Execute non-destructive inspections (visual, X-ray/CT, resistance/leak checks) before destructive teardown or end-of-line bench cycling that might erase transient evidence (e.g., loose crimp, debris, intermittent seal).
- Conditional Boundary Testing: Standard EOL tests at ambient 23 C often miss field failures triggered by thermal extremes, vibration, voltage drop, or moisture ingress.

## No-Trouble-Found (NTF) Verification Rules
Never classify a field claim as NTF ('No Trouble Found') solely because a standard EOL bench test passes:
1. Confirm measurement system capability (VDA 5 / Gage R&R) and test-stand correlation against customer diagnostic fault codes.
2. Replicate field boundary conditions (temperature cycling, mechanical load, dynamic actuation, fluid exposure).
3. Document formal customer-supplier NTF test coverage whenever repeated returns exhibit identical symptom patterns.

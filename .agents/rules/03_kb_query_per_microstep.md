# Rule 03: Mandatory Knowledge Base Query per Microstep (Plan & Act Mode)

## 1. Mandatory Consultation Requirement
Before executing **every microstep** in both **Plan Mode** and **Act Mode**, query the curated Knowledge Base under `dist_librechat/02_file_search_kb/` (using `00_kb_navigation_index.json` Tier-1 operative guides first) before designing schemas, editing prompts, writing domain logic, or emitting normative claims.

## 2. Execution Protocol
1. Identify the relevant discipline (`Pre-8D`, `D0..D8`, `Risk-Assessment`, `Cross-Cutting`) and read the matching `TIER_1_OPERATIVE` files in `dist_librechat/02_file_search_kb/`.
2. Cross-check normative thresholds, Excel coordinate assumptions, UX rules, and tool-routing invariants directly against the KB content before saving changes.
3. Never evaluate active case uploads through `File Search` in LibreChat runtime — route active case files strictly through `Code Interpreter` (`/mnt/data/case_kb_master.json`).

# Workflow 03: Fresh-Context Adversarial Audit & Public-Release Gate

1. Execute independent fresh-context audit (`adversarial-8d-evaluator`) against `dist_librechat/` across all 8 prompt/architecture dimensions (target >= 92/100) and all 12 mandatory scenarios, recording results in `dist_librechat/04_evals_and_setup/EVAL_REPORT.md`.
2. Execute the mandatory hard public-release gate (MUST exit 0 before any git commit/push):
   `uv run scripts_factory/99_public_release_gate.py`
   - Verifies 0 corporate/PII leakage across all files, `.xlsx` XML/cells, and `.zip` archives.
   - Verifies 0 German umlauts/eszett or German domain keywords.
   - Verifies MIT governance metadata and zero raw PDFs / quarantine directories.

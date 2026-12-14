# Workflow 01: Generate Generic VDA/AIAG Templates & Clean-Room English Knowledge Base

1. Ensure project-local runtime is synced:
   `uv sync`
2. Generate the 5 generic VDA/AIAG English `.xlsx` templates and `template_registry.json`:
   `uv run scripts_factory/01_generate_vda_aiag_templates.py`
3. Validate the copyright-safe English File Search KB (chunk sizes <= 1,800 chars, valid frontmatter, 0 mojibake):
   `uv run scripts_factory/03_validate_file_search_kb.py`
4. Rebuild `00_kb_navigation_index.json` (Tier-1 before Tier-2) and mirror to `8d-case-core`:
   `uv run scripts_factory/04_build_kb_navigation_index.py`

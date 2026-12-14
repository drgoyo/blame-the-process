# Workflow 02: Package Modular LibreChat Skills & Release Archive

1. Package all 10 modular skills + `blame-the-process-all-in-one-skill.zip`:
   `uv run scripts_factory/04_package_modular_skills.py`
2. Run the governance & bundle validator across all 10 skills, prompts, scripts, and 5 templates:
   `uv run dist_librechat/03_librechat_skills/scripts/validate_skill_bundle.py`
3. Run the end-to-end pytest verification suite:
   `uv run pytest -v dist_librechat/04_evals_and_setup/tests/test_end_to_end.py`
4. Build the self-contained LibreChat deployment archive + SHA-256 manifest:
   `uv run scripts_factory/05_build_release_package.py`

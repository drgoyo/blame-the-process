# Workflow 02: Package Modular Skills & Multi-Platform Release Archives (`v1.5.0`)

1. Package all 11 modular skills + `blame-the-process-all-in-one-skill.zip`:
   `uv run scripts_factory/04_package_modular_skills.py`
2. Run the governance & bundle validator across all 11 skills, prompts, 22 scripts, and 5 templates:
   `uv run dist_librechat/03_librechat_skills/scripts/validate_skill_bundle.py`
3. Compile all 5 `agentskills.io` platform targets (`librechat`, `gemini`, `openai`, `claude`, `openwebui`) and 6 release ZIPs:
   `uv run scripts_factory/06_build_multiplatform_releases.py`
4. Run the public zero-leak & English-only release gate and full pytest suite:
   `uv run scripts_factory/99_public_release_gate.py && uv run pytest -v`

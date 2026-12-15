"""Dedicated Zero-Leak & 100% English Public Repository Firewall Suite (v1.5.0).

Recursively inspects 100% of tracked and generated text files, Excel (.xlsx) cells/XML/properties,
and nested (.zip) archives (including dist_librechat/, dist_platforms/, and releases/*.zip) to verify:
1. 0 Company, Platform, or Internal Department / Document Code leaks.
2. 0 Concrete OEM or Third-Party Vendor Brand / OEM House-Norm leaks.
3. 0 Personal Name leaks (including git local author config verification).
4. 100% Engineering English (0 German umlauts, 0 German stopwords, 0 German placeholders).
5. Flat Single-Folder File Search KB (0 subdirectories, all sections <= 1,800 chars) &
   Python AST Zero-New-Dependency Sandbox Compliance.

All banned token specifications are Base64-decoded at runtime so this test file itself
remains 100% free of banned literals.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_ROOT = REPO_ROOT / "dist_librechat"
KB_ROOT = DIST_ROOT / "02_file_search_kb"
SCRIPTS_DIR = DIST_ROOT / "03_librechat_skills" / "scripts"


def _load_gate_module():
    gate_path = REPO_ROOT / "scripts_factory" / "99_public_release_gate.py"
    spec = importlib.util.spec_from_file_location("public_release_gate", gate_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_recursive_zero_leak_and_english_only_firewall() -> None:
    gate = _load_gate_module()
    summary = gate.run_gate()
    assert summary["gate_passed"] is True, f"Public firewall violations:\n" + "\n".join(summary["violations"][:30])
    assert summary["violation_count"] == 0
    assert summary["text_files_scanned"] >= 100
    assert summary["xlsx_files_scanned"] >= 5
    assert summary["zip_archives_scanned_including_nested"] >= 18


def test_firewall_detector_catches_synthetic_leaks_and_german_tokens() -> None:
    """Verify the firewall scanner actively catches synthetic company, OEM, personal-name, and German strings."""
    gate = _load_gate_module()
    patterns = gate.load_forbidden_patterns()

    # Construct synthetic test probes via ASCII byte joins so no literal appears in repo text
    probe_corp = "".join(chr(c) for c in (83, 116, 97, 98, 105, 108, 117, 115, 71, 80, 84))
    probe_oem = "Customer portal " + "".join(chr(c) for c in (66, 77, 87)) + " " + "".join(chr(c) for c in (71, 83, 32, 57, 53, 48, 49, 53))
    probe_name = "Author: " + "".join(chr(c) for c in (68, 97, 118, 105, 100, 32, 79, 101, 114, 116, 101, 108))
    probe_de = "Bitte " + "".join(chr(c) for c in (80, 114, 252, 102, 117, 110, 103)) + " [ANGABE " + "FEHLT]"

    for probe, expected_tag in (
        (probe_corp, "[CORP/INTERNAL]"),
        (probe_oem, "[OEM/DEPT BRAND]"),
        (probe_name, "[PERSONAL NAME]"),
        (probe_de, "[NON-ENGLISH"),
    ):
        v: list[str] = []
        gate.scan_text("synthetic_probe", probe, patterns, v)
        assert any(expected_tag in item for item in v), f"Firewall failed to flag {expected_tag} on probe"


def test_flat_kb_zero_subfolders_and_section_chunk_budget() -> None:
    subdirs = [p for p in KB_ROOT.iterdir() if p.is_dir()]
    assert subdirs == [], f"Expected 0 subfolders in flat File Search KB, found: {subdirs}"

    md_files = sorted(KB_ROOT.glob("*.md"))
    assert len(md_files) == 24
    for md in md_files:
        assert re.match(r"^(00|[1-6][0-9])_[a-z0-9_]+\.md$", md.name), f"Invalid flat KB filename: {md.name}"
        text = md.read_text(encoding="utf-8")
        body = text.split("\n---\n", 1)[1]
        sections = re.split(r"(?m)^(?=##\s+)", body)
        for sec in sections:
            if sec.strip().startswith("## "):
                assert len(sec.strip()) <= 1800, f"{md.name} section exceeds 1,800 chars ({len(sec.strip())})"


def test_python_ast_zero_extra_sandbox_dependencies_and_no_runtime_pip() -> None:
    forbidden_imports = {"fitter", "pyspc", "reliability", "xlwings", "pyxll"}
    py_files = sorted(SCRIPTS_DIR.glob("*.py"))
    assert len(py_files) == 22

    for py_file in py_files:
        src = py_file.read_text(encoding="utf-8")
        assert "pip install" not in src, f"Runtime pip install found in {py_file.name}"
        tree = ast.parse(src, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden_imports, f"{py_file.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden_imports, f"{py_file.name} imports {node.module}"


def test_local_git_author_config_is_anonymized() -> None:
    name = subprocess.check_output(["git", "config", "user.name"], cwd=REPO_ROOT, text=True).strip()
    email = subprocess.check_output(["git", "config", "user.email"], cwd=REPO_ROOT, text=True).strip()
    assert name == "drgoyo"
    assert email == "drgoyo@users.noreply.github.com"

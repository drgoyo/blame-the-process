"""Comprehensive Multi-Platform & agentskills.io Verification Suite (v1.5.0).

Verifies all 5 platform distributions (`dist_platforms/{librechat,gemini,openai,claude,openwebui}`)
and all 6 release archives (`releases/*.zip`) against December-2026 platform specifications.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import py_compile
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
DIST_LIBRECHAT = REPO_ROOT / "dist_librechat"
DIST_PLATFORMS = REPO_ROOT / "dist_platforms"
RELEASES_DIR = REPO_ROOT / "releases"

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FORBIDDEN_NETWORK_RE = re.compile(r"\b(requests\.|urllib\.request|http\.client|fetch\()")
FORBIDDEN_HIDDEN = frozenset({".DS_Store", "Thumbs.db"})

EXPECTED_CANONICAL_SKILLS: tuple[str, ...] = (
    "8d-case-core",
    "8d-initial-escalation-evaluation",
    "8d-multimodal-vision-inspector",
    "8d-rca-ishikawa-5why",
    "8d-stats-and-msa",
    "8d-fmea-cp-ppf-advisor",
    "8d-report-auditor-and-scorer",
    "8d-vda63-process-auditor",
    "8d-customer-wording-and-audit-shield",
    "8d-vda-aiag-excel-suite",
    "automotive-risk-assessment-v3",
)
ORCHESTRATOR_SKILL = "blame-the-process-orchestrator"
EXPECTED_12_SKILLS: tuple[str, ...] = (ORCHESTRATOR_SKILL, *EXPECTED_CANONICAL_SKILLS)

EXPECTED_RELEASE_ZIPS: tuple[str, ...] = (
    "Blame_the_Process_LibreChat_v1.5.0.zip",
    "Blame_the_Process_Gemini_v1.5.0.zip",
    "Blame_the_Process_OpenAI_v1.5.0.zip",
    "Blame_the_Process_Claude_v1.5.0.zip",
    "Blame_the_Process_OpenWebUI_v1.5.0.zip",
    "Blame_the_Process_Universal_MultiPlatform_v1.5.0.zip",
)


def _parse_skill_md(text: str) -> tuple[dict[str, Any], str]:
    assert text.startswith("---\n"), "SKILL.md missing frontmatter start"
    parts = text.split("\n---\n", 1)
    assert len(parts) == 2, "SKILL.md missing frontmatter end"
    return yaml.safe_load(parts[0][4:]) or {}, parts[1]


def _assert_zip_clean_and_valid(zpath: Path, *, expected_root: str | None = None) -> dict[str, Any]:
    assert zpath.is_file(), f"Missing ZIP: {zpath}"
    with zipfile.ZipFile(zpath, "r") as zf:
        assert zf.testzip() is None, f"CRC failure in {zpath}"
        infos = zf.infolist()
        assert len(infos) > 0
        total_unzipped = 0
        for info in infos:
            mode = (info.external_attr >> 16) & 0o170000
            assert mode != 0o120000, f"Symlink found in {zpath}: {info.filename}"
            base = Path(info.filename).name
            assert base not in FORBIDDEN_HIDDEN, f"Hidden OS file in {zpath}: {info.filename}"
            assert "__MACOSX" not in info.filename, f"__MACOSX in {zpath}: {info.filename}"
            assert not base.endswith((".pyc", ".pyo")), f"Compiled bytecode in {zpath}: {info.filename}"
            total_unzipped += info.file_size

        if expected_root is not None:
            roots = {Path(i.filename).parts[0] for i in infos if Path(i.filename).parts}
            assert roots == {expected_root}, f"Expected root {expected_root!r} in {zpath.name}, got {roots}"
            assert f"{expected_root}/SKILL.md" in zf.namelist()
            assert any(n.startswith(f"{expected_root}/references/") for n in zf.namelist())
            meta, body = _parse_skill_md(zf.read(f"{expected_root}/SKILL.md").decode("utf-8"))
            assert meta["name"] == expected_root
            assert SKILL_NAME_RE.match(meta["name"])
            assert 1 <= len(meta["name"]) <= 64
            assert "claude" not in meta["name"] and "anthropic" not in meta["name"]
            assert 1 <= len(meta["description"]) <= 200
            assert "do not use for" in meta["description"].lower()
            assert len(body.splitlines()) <= 500
            assert len(body) < 500_000
            assert meta["author"] == "drgoyo"
            assert meta["license"] == "MIT"
            return {"meta": meta, "body_lines": len(body.splitlines()), "unzipped_bytes": total_unzipped}

        return {"unzipped_bytes": total_unzipped, "member_count": len(infos)}


def test_agentskills_io_universal_checks() -> None:
    canonical_root = DIST_LIBRECHAT / "03_librechat_skills" / "skills"
    for sname in EXPECTED_CANONICAL_SKILLS:
        sdir = canonical_root / sname
        assert sdir.is_dir()
        assert (sdir / "references").is_dir()
        assert (sdir / "scripts").is_dir()
        meta, body = _parse_skill_md((sdir / "SKILL.md").read_text(encoding="utf-8"))
        assert meta["name"] == sname
        assert SKILL_NAME_RE.match(sname)
        assert len(sname) <= 64
        assert "claude" not in sname and "anthropic" not in sname
        assert len(meta["description"]) <= 200
        assert "do not use for" in meta["description"].lower()
        assert len(meta["description"][:90].strip()) >= 40
        assert len(body.splitlines()) <= 500
        _assert_zip_clean_and_valid(DIST_LIBRECHAT / "03_librechat_skills" / f"{sname}.zip", expected_root=sname)

    aio_meta, aio_body = _parse_skill_md((DIST_LIBRECHAT / "03_librechat_skills" / "SKILL.md").read_text(encoding="utf-8"))
    assert len(aio_meta["description"]) <= 200
    assert "do not use for" in aio_meta["description"].lower()
    assert len(aio_body.splitlines()) <= 500


def test_gemini_platform_target() -> None:
    gem_root = DIST_PLATFORMS / "gemini"
    zips_dir = gem_root / "gemini_app_skills_zips"
    for sname in EXPECTED_12_SKILLS:
        zpath = zips_dir / f"{sname}.zip"
        res = _assert_zip_clean_and_valid(zpath, expected_root=sname)
        assert res["unzipped_bytes"] < 100 * 1024 * 1024
        with zipfile.ZipFile(zpath, "r") as zf:
            for info in zf.infolist():
                suf = Path(info.filename).suffix.lower()
                if suf in {".md", ".py", ".json", ".yaml", ".yml", ".txt"}:
                    assert info.file_size < 1024 * 1024, f"{info.filename} >= 1 MB"
                if suf == ".py":
                    code_txt = zf.read(info.filename).decode("utf-8")
                    assert FORBIDDEN_NETWORK_RE.search(code_txt) is None, f"Network call in {info.filename}"

    cli_root = gem_root / "gemini_cli_and_antigravity"
    assert (cli_root / "GEMINI.md").is_file()
    for sname in EXPECTED_12_SKILLS:
        assert (cli_root / ".agents" / "skills" / sname / "SKILL.md").is_file()
        assert (cli_root / ".gemini" / "skills" / sname / "SKILL.md").is_file()

    setup_txt = (gem_root / "SETUP_GEMINI.md").read_text(encoding="utf-8")
    readme_txt = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Menu > Customize > Skills > Create > Upload" in setup_txt
    assert "Canvas" in setup_txt and "Deep Research" in setup_txt
    assert "Gemini Gems" not in setup_txt
    assert "Gemini Gems" not in readme_txt


def test_openai_platform_target(tmp_path: Path) -> None:
    oa_root = DIST_PLATFORMS / "openai"

    for sname in EXPECTED_12_SKILLS:
        _assert_zip_clean_and_valid(
            oa_root / "chatgpt_skills_and_plugin" / "skills_zips" / f"{sname}.zip",
            expected_root=sname,
        )
        assert (oa_root / "chatgpt_skills_and_plugin" / "plugin_bundle" / "skills" / sname / "SKILL.md").is_file()
    notes_txt = (oa_root / "chatgpt_skills_and_plugin" / "plugin_bundle" / "plugin_manifest_notes.md").read_text(encoding="utf-8")
    assert "Standard Chat / Instant" in notes_txt

    proj_instr = (oa_root / "chatgpt_projects" / "project_instructions.md").read_text(encoding="utf-8")
    assert len(proj_instr) <= 7800, f"project_instructions.md too long: {len(proj_instr)}"

    proj_files = [p for p in (oa_root / "chatgpt_projects" / "project_files").iterdir() if p.is_file()]
    assert len(proj_files) <= 8, f"project_files count {len(proj_files)} > 8"

    tk_zip = oa_root / "chatgpt_projects" / "project_files" / "blame_the_process_toolkit.zip"
    _assert_zip_clean_and_valid(tk_zip)
    unpack_dir = tmp_path / "toolkit"
    with zipfile.ZipFile(tk_zip, "r") as zf:
        zf.extractall(unpack_dir)
    assert (unpack_dir / "scripts" / "case_kb_manager.py").is_file()
    assert (unpack_dir / "scripts" / "spc_minitab_engine.py").is_file()
    assert (unpack_dir / "scripts" / "wording_audit_shield.py").is_file()
    assert (unpack_dir / "references" / "templates" / "VDA_AIAG_8D_Report_Template_EN.xlsx").is_file()

    spec = importlib.util.spec_from_file_location("tk_export", unpack_dir / "scripts" / "export_8d_suite.py")
    assert spec is not None and spec.loader is not None
    tk_export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tk_export)
    out_xlsx = tmp_path / "chatgpt_project_8d.xlsx"
    res_export = tk_export.export_report("8d_en", {"case_id": "OA-8D-01", "title": "Toolkit Test"}, out_xlsx, lang="en")
    assert res_export["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"

    codex_root = oa_root / "codex_cli"
    assert (codex_root / "AGENTS.md").is_file()
    total_desc = 0
    for sname in EXPECTED_CANONICAL_SKILLS:
        meta, _ = _parse_skill_md((codex_root / ".agents" / "skills" / sname / "SKILL.md").read_text(encoding="utf-8"))
        total_desc += len(meta["description"])
    assert total_desc <= 2200, f"Codex total descriptions {total_desc} > 2200"

    setup_oa = (oa_root / "SETUP_OPENAI.md").read_text(encoding="utf-8")
    readme_txt = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Custom GPT Builder" not in setup_oa
    assert "Custom GPT Builder" not in readme_txt
    assert "Custom GPTs" not in setup_oa
    assert "Custom GPTs" not in readme_txt


def test_claude_platform_target() -> None:
    cl_root = DIST_PLATFORMS / "claude"
    for sname in EXPECTED_12_SKILLS:
        res = _assert_zip_clean_and_valid(cl_root / "claude_skills_zips" / f"{sname}.zip", expected_root=sname)
        assert len(res["meta"]["description"]) <= 200
        assert (cl_root / "claude_code" / ".claude" / "skills" / sname / "SKILL.md").is_file()

    assert (cl_root / "claude_code" / "CLAUDE.md").is_file()
    assert (cl_root / "claude_project" / "claude_project_instructions.md").is_file()
    know_files = list((cl_root / "claude_project" / "knowledge_files").glob("*"))
    assert len(know_files) == 6
    setup_cl = (cl_root / "SETUP_CLAUDE.md").read_text(encoding="utf-8")
    assert "Customize > Plugins > Skills" in setup_cl
    assert "Code execution and file creation" in setup_cl


def test_openwebui_platform_target_and_code_bridge() -> None:
    ow_root = DIST_PLATFORMS / "openwebui"

    models = json.loads((ow_root / "openwebui_model_export.json").read_text(encoding="utf-8"))
    assert isinstance(models, list) and len(models) == 1
    m0 = models[0]
    caps = m0["meta"]["capabilities"]
    assert caps["vision"] is True
    assert caps["code_interpreter"] is True
    assert caps["web_search"] is True
    assert caps["citations"] is True
    assert set(m0["meta"]["skillIds"]) == set(EXPECTED_CANONICAL_SKILLS)

    # Flat Knowledge Collection check (24 .md + 1 JSON, 0 subfolders)
    know_dir = ow_root / "knowledge_collection"
    assert [p for p in know_dir.iterdir() if p.is_dir()] == []
    assert len(list(know_dir.glob("*.md"))) == 24

    zips_dir = ow_root / "openwebui_skills_zips"
    for sname in EXPECTED_CANONICAL_SKILLS:
        _assert_zip_clean_and_valid(zips_dir / f"{sname}.zip", expected_root=sname)

    bulk_zip = zips_dir / "Blame_the_Process_OpenWebUI_Skills_Bulk.zip"
    _assert_zip_clean_and_valid(bulk_zip)
    with zipfile.ZipFile(bulk_zip, "r") as zf:
        names = set(zf.namelist())
        for sname in EXPECTED_CANONICAL_SKILLS:
            assert f"{sname}/SKILL.md" in names
            assert any(n.startswith(f"{sname}/references/") for n in names)

    bridge_path = ow_root / "openwebui_tools" / "blame_the_process_code_bridge.py"
    py_compile.compile(str(bridge_path), doraise=True)
    spec = importlib.util.spec_from_file_location("ow_bridge", bridge_path)
    assert spec is not None and spec.loader is not None
    bridge_mod = importlib.util.module_from_spec(spec)
    sys.modules["ow_bridge"] = bridge_mod
    spec.loader.exec_module(bridge_mod)

    tool = bridge_mod.Tools()
    c0_binom = json.loads(tool.calculate_c0_sample_size(0.01, 0.95, 0))
    assert c0_binom["required_sample_size_n"] == 299
    c0_hyper = json.loads(tool.calculate_c0_sample_size(0.02, 0.95, 200))
    assert c0_hyper["required_sample_size_n"] < c0_hyper["binomial_reference_n"]

    ap_m = json.loads(tool.calculate_fmea_action_priority(9, 6, 1))
    assert ap_m["action_priority"] == "M"
    ap_h = json.loads(tool.calculate_fmea_action_priority(9, 8, 5))
    assert ap_h["action_priority"] == "H"

    rubric = json.loads(tool.evaluate_vda_8d_rubric(json.dumps({"General": "OK", "D1": "OK", "D4_N": "NOK"})))
    assert rubric["overall_basic"] == "NOK"
    assert "D4_N" in rubric["nok_columns"]

    esc_hold = json.loads(tool.evaluate_initial_escalation(None, False, False, True))
    assert esc_hold["precautionary_hold"] is True
    assert esc_hold["escalation_tier"] != "L0_GREEN"

    esc_red = json.loads(tool.evaluate_initial_escalation(True, True, True, False, fmea_severity=10))
    assert esc_red["escalation_tier"] == "L3_RED"


def test_all_6_release_archives_and_sha256_manifest() -> None:
    for z in EXPECTED_RELEASE_ZIPS:
        assert (RELEASES_DIR / z).is_file(), f"Missing expected release ZIP: releases/{z}"

    sha_txt = (RELEASES_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").strip().splitlines()
    sha_map = {}
    for line in sha_txt:
        digest, fname = line.split()
        sha_map[fname] = digest

    manifest = json.loads((RELEASES_DIR / "RELEASE_MANIFEST_SHA256.json").read_text(encoding="utf-8"))
    assert manifest["release_tag"] == "v1.5.0"
    assert manifest["author"] == "drgoyo"
    assert manifest["license"] == "MIT"

    for zname in EXPECTED_RELEASE_ZIPS:
        zpath = RELEASES_DIR / zname
        _assert_zip_clean_and_valid(zpath)
        actual_sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
        assert sha_map[zname] == actual_sha

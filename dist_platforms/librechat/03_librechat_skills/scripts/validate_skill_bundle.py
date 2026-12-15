#!/usr/bin/env python3
"""Modular agentskills.io & LibreChat skill bundle validator (frontmatter, governance, syntax, templates, and ZIP integrity).

Adapted from MIT-licensed Quality-Engineering-Skills validation concepts.
Author: drgoyo
License: MIT
"""

from __future__ import annotations

import json
import py_compile
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
import yaml

AUTHOR = "drgoyo"
LICENSE = "MIT"

EXPECTED_SKILLS: tuple[str, ...] = (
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

REQUIRED_FRONTMATTER_KEYS = (
    "name",
    "version",
    "author",
    "license",
    "description",
    "min_librechat_version",
    "recommended_librechat_version",
    "librechat_features_required",
    "tools_in_context",
)


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        raise ValueError("Missing YAML frontmatter delimiter '---'")
    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        raise ValueError("Unterminated YAML frontmatter")
    meta = yaml.safe_load(parts[0][4:])
    return meta or {}, parts[1]


def validate_skill_folder(skill_dir: Path) -> list[str]:
    """Validate an individual modular skill folder against agentskills.io & MIT governance rules."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    license_file = skill_dir / "LICENSE"

    if not skill_md.is_file():
        return [f"{skill_dir.name}: missing SKILL.md"]
    if not license_file.is_file():
        errors.append(f"{skill_dir.name}: missing MIT LICENSE file")
    else:
        lic_txt = license_file.read_text(encoding="utf-8")
        if "MIT" not in lic_txt or AUTHOR not in lic_txt:
            errors.append(f"{skill_dir.name}: LICENSE missing MIT or {AUTHOR}")

    text = skill_md.read_text(encoding="utf-8")
    try:
        meta, body = _parse_frontmatter(text)
    except Exception as exc:
        return errors + [f"{skill_dir.name}: invalid frontmatter ({exc})"]

    for key in REQUIRED_FRONTMATTER_KEYS:
        if key not in meta:
            errors.append(f"{skill_dir.name}: frontmatter missing '{key}'")

    if meta.get("author") != AUTHOR:
        errors.append(f"{skill_dir.name}: author must be '{AUTHOR}'")
    if meta.get("license") != "MIT":
        errors.append(f"{skill_dir.name}: license must be 'MIT'")
    desc = str(meta.get("description", ""))
    if len(desc) > 200:
        errors.append(f"{skill_dir.name}: description length {len(desc)} > 200")
    if "do not use for" not in desc.lower():
        errors.append(f"{skill_dir.name}: description missing 'Do not use for...' exclusion trigger")
    if len(body.splitlines()) > 500:
        errors.append(f"{skill_dir.name}: SKILL.md body exceeds 500 lines")
    if "## Runtime & Tool Context" not in body:
        errors.append(f"{skill_dir.name}: body missing '## Runtime & Tool Context'")
    if "## Required Execution Checklist" not in body:
        errors.append(f"{skill_dir.name}: body missing '## Required Execution Checklist'")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for py_file in sorted(scripts_dir.glob("*.py")):
            try:
                py_compile.compile(str(py_file), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"{skill_dir.name}: compile error in {py_file.name}: {exc}")

    tpl_dir = skill_dir / "references" / "templates"
    if tpl_dir.is_dir():
        for xlsx in sorted(tpl_dir.glob("*.xlsx")):
            try:
                wb = openpyxl.load_workbook(xlsx, keep_vba=False, data_only=False)
                wb.close()
            except Exception as exc:
                errors.append(f"{skill_dir.name}: unreadable template {xlsx.name}: {exc}")

    return errors


def validate_bundle(skills_root: Path) -> dict[str, Any]:
    """Validate all 11 modular skills, standalone shared templates, and packaged ZIPs."""
    errors: list[str] = []
    skills_dir = skills_root / "skills"
    checked_skills: list[str] = []

    for skill_name in EXPECTED_SKILLS:
        sdir = skills_dir / skill_name
        if not sdir.is_dir():
            errors.append(f"Missing modular skill folder: {skill_name}")
            continue
        checked_skills.append(skill_name)
        errors.extend(validate_skill_folder(sdir))

        zpath = skills_root / f"{skill_name}.zip"
        if not zpath.is_file():
            errors.append(f"Missing packaged skill ZIP: {zpath.name}")
        else:
            with zipfile.ZipFile(zpath, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    errors.append(f"Corrupt ZIP CRC in {zpath.name}: {bad}")

    aio_zip = skills_root / "blame-the-process-all-in-one-skill.zip"
    if not aio_zip.is_file():
        errors.append(f"Missing All-in-One ZIP: {aio_zip.name}")
    else:
        with zipfile.ZipFile(aio_zip, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                errors.append(f"Corrupt ZIP CRC in {aio_zip.name}: {bad}")

    scripts_count = len(list((skills_root / "scripts").glob("*.py")))
    return {
        "passed": len(errors) == 0,
        "skills_checked": len(checked_skills),
        "scripts_checked": scripts_count,
        "errors": errors,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    result = validate_bundle(root)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)

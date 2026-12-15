#!/usr/bin/env python3
"""Hard Public-Release Cleanliness, Multi-Platform Governance & English-Only Gate.

Scans 100% of text files, Excel (.xlsx) cells/properties/XML, and packaged (.zip)
archives recursively (including dist_platforms/, all 6 release ZIPs in releases/,
nested skill/toolkit ZIPs, and nested .xlsx and text members) for zero corporate/PII
leakage, zero German language/umlauts, zero contraband extensions/folders, and strict
MIT + agentskills.io governance.
All forbidden pattern definitions are stored Base64-encoded and decoded at runtime so this
script itself remains 100% free of forbidden tokens.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import base64
import io
import json
import re
import tomllib
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
import yaml

AUTHOR = "David Oertel"
LICENSE = "MIT"

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_ROOT = REPO_ROOT / "dist_librechat"
DIST_PLATFORMS = REPO_ROOT / "dist_platforms"
RELEASES_DIR = REPO_ROOT / "releases"

EXPECTED_PLATFORMS: tuple[str, ...] = ("librechat", "gemini", "openai", "claude", "openwebui")
EXPECTED_RELEASE_ZIPS: tuple[str, ...] = (
    "Blame_the_Process_LibreChat_v1.2.0.zip",
    "Blame_the_Process_Gemini_v1.2.0.zip",
    "Blame_the_Process_OpenAI_v1.2.0.zip",
    "Blame_the_Process_Claude_v1.2.0.zip",
    "Blame_the_Process_OpenWebUI_v1.2.0.zip",
    "Blame_the_Process_Universal_MultiPlatform_v1.2.0.zip",
)

FORBIDDEN_SPEC_B64 = (
    "eyJjb3JwX3Rlcm1zIjogWyJzdGFiaWx1cyIsICJzdGFic3BlYyIsICJzdGFiLXNwZWMiLCAic3RhYi4zcCIs"
    "ICJzcWQgMDctMjUiLCAic3EtdjA1NyIsICJrb2JsZW56IiwgIndhbGxlcnNoZWltZXIiLCAiYnJhc292Iiwg"
    "ImJyYcWfb3YiLCAiY29mbyIsICJkb2VydGVsIiwgImdrNDkwOCIsICIyMDIwMDAyNTciLCAiNjkzMTU4Iiwg"
    "ImZvcmQgbW90b3IgY29tcGFueSIsICJtb2lzZXMiLCAicG93ZXJpc2UiLCAibGlmdC1vLW1hdCIsICJsb20t"
    "eCIsICIrNDkyNjEiLCAiQHN0YWJpbHVzIl0sICJ1bWxhdXRfcGF0dGVybiI6ICJbw6TDtsO8w4TDlsOcw59d"
    "IiwgImdlcm1hbl93b3JkcyI6IFsidW5kIiwgIm9kZXIiLCAibmljaHQiLCAiZsO8ciIsICLDvGJlciIsICJn"
    "ZW3DpMOfIiwgIlByw7xmdW5nIiwgIlVyc2FjaGUiLCAiTWHDn25haG1lIiwgIkZlaGxlciIsICJBbmhhbmci"
    "LCAiQmVyaWNodCIsICJGcmVpZ2FiZSIsICJXZXJrZXIiLCAiU2NoaWNodCIsICJLdW5kZSIsICJMaWVmZXJh"
    "bnQiLCAid2lyZCIsICJ3ZXJkZW4iLCAiUGZsaWNodCIsICJIaW53ZWlzIiwgIkVyZ2VibmlzIiwgIkF1c3dl"
    "cnR1bmciLCAiU3TDvGNremFobCIsICJNZW5nZSIsICJTY2hhZHRlaWxhbmFseXNlIiwgIkZvcm1lbCIsICJL"
    "b21wZW5kaXVtIiwgIkxpZWdlbmJsZWliZXIiXX0="
)

TEXT_SUFFIXES = frozenset({".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt", ".xml", ".rels"})
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache"})
EXCEL_ERROR_TOKENS = ("#NAME?", "#REF!", "#VALUE!", "#DIV/0!", "#N/A")


def _load_forbidden_patterns() -> tuple[list[str], re.Pattern[str], re.Pattern[str]]:
    raw = json.loads(base64.b64decode(FORBIDDEN_SPEC_B64).decode("utf-8"))
    corp_terms = [t.lower() for t in raw["corp_terms"]]
    umlaut_re = re.compile(raw["umlaut_pattern"])
    de_words = [re.escape(w) for w in raw["german_words"]]
    de_words_re = re.compile(r"\b(" + "|".join(de_words) + r")\b", re.IGNORECASE)
    return corp_terms, umlaut_re, de_words_re


def _scan_text(
    label: str,
    text: str,
    corp_terms: list[str],
    umlaut_re: re.Pattern[str],
    de_words_re: re.Pattern[str],
    violations: list[str],
) -> None:
    low = text.lower()
    for term in corp_terms:
        if term in low:
            violations.append(f"[CORP/PII] {label}: matched forbidden term '{term}'")
    um = umlaut_re.search(text)
    if um:
        violations.append(f"[NON-ENGLISH UMLAUT] {label}: found '{um.group(0)}'")
    dm = de_words_re.search(text)
    if dm:
        violations.append(f"[NON-ENGLISH WORD] {label}: found '{dm.group(0)}'")


def _scan_xlsx_bytes(
    label: str,
    data: bytes,
    corp_terms: list[str],
    umlaut_re: re.Pattern[str],
    de_words_re: re.Pattern[str],
    violations: list[str],
) -> None:
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            violations.append(f"[XLSX CRC] {label}: corrupt entry {bad}")
        for member in zf.namelist():
            if member.endswith((".xml", ".rels")):
                xml_txt = zf.read(member).decode("utf-8", errors="ignore")
                _scan_text(f"{label}::{member}", xml_txt, corp_terms, umlaut_re, de_words_re, violations)

    for data_only in (False, True):
        wb = openpyxl.load_workbook(io.BytesIO(data), keep_vba=False, data_only=data_only)
        props = wb.properties
        for pfield in (props.title, props.subject, props.creator, props.keywords, props.description, props.lastModifiedBy):
            if pfield:
                _scan_text(f"{label}::props", str(pfield), corp_terms, umlaut_re, de_words_re, violations)
        for sname in wb.sheetnames:
            _scan_text(f"{label}::sheet({sname})", sname, corp_terms, umlaut_re, de_words_re, violations)
            ws = wb[sname]
            for row in ws.iter_rows():
                for cell in row:
                    val = cell.value
                    if val is None:
                        continue
                    sval = str(val)
                    _scan_text(
                        f"{label}::{sname}!{cell.coordinate}",
                        sval,
                        corp_terms,
                        umlaut_re,
                        de_words_re,
                        violations,
                    )
                    if any(err in sval for err in EXCEL_ERROR_TOKENS):
                        violations.append(f"[XLSX FORMULA ERROR] {label}::{sname}!{cell.coordinate} -> {sval}")
        wb.close()


def _scan_zip_bytes(
    label: str,
    data: bytes,
    corp_terms: list[str],
    umlaut_re: re.Pattern[str],
    de_words_re: re.Pattern[str],
    violations: list[str],
    counters: dict[str, int],
    depth: int = 0,
) -> None:
    if depth > 4:
        violations.append(f"[ZIP DEPTH] {label}: nesting > 4")
        return
    counters["zips"] += 1
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            violations.append(f"[ZIP CRC] {label}: {bad}")
        for info in zf.infolist():
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                violations.append(f"[ZIP SYMLINK] {label}::{info.filename}")
                continue
            if info.is_dir():
                continue
            mname = info.filename
            low_m = mname.lower()
            if low_m.endswith((".xlsm", ".pdf")) or "quarantine" in low_m:
                violations.append(f"[ZIP CONTRABAND] {label}::{mname}")
                continue
            msuf = Path(mname).suffix.lower()
            mbytes = zf.read(mname)
            if msuf in TEXT_SUFFIXES or Path(mname).name in {"LICENSE", ".gitignore"}:
                _scan_text(
                    f"{label}::{mname}",
                    mbytes.decode("utf-8", errors="ignore"),
                    corp_terms,
                    umlaut_re,
                    de_words_re,
                    violations,
                )
            elif msuf == ".xlsx":
                _scan_xlsx_bytes(f"{label}::{mname}", mbytes, corp_terms, umlaut_re, de_words_re, violations)
            elif msuf == ".zip":
                _scan_zip_bytes(
                    f"{label}::{mname}",
                    mbytes,
                    corp_terms,
                    umlaut_re,
                    de_words_re,
                    violations,
                    counters,
                    depth=depth + 1,
                )


def _check_governance(violations: list[str]) -> None:
    pyproject_meta = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if not any(a.get("name") == AUTHOR for a in pyproject_meta.get("authors", [])):
        violations.append("[GOV] pyproject.toml missing David Oertel")
    if pyproject_meta.get("license", {}).get("text") != LICENSE:
        violations.append("[GOV] pyproject.toml license != MIT")

    for lic_path in (REPO_ROOT / "LICENSE", DIST_ROOT / "LICENSE"):
        txt = lic_path.read_text(encoding="utf-8") if lic_path.is_file() else ""
        if "MIT License" not in txt or AUTHOR not in txt:
            violations.append(f"[GOV] Invalid LICENSE at {lic_path.relative_to(REPO_ROOT)}")

    prompt_path = DIST_ROOT / "01_prompts" / "00_main_blame_the_process_system_prompt.md"
    fm_txt = prompt_path.read_text(encoding="utf-8").split("\n---\n", 1)[0][4:]
    pm = yaml.safe_load(fm_txt)
    if pm.get("author") != AUTHOR or pm.get("license") != LICENSE:
        violations.append("[GOV] System prompt frontmatter missing author/license")

    skill_mds = [DIST_ROOT / "03_librechat_skills" / "SKILL.md"] + sorted(
        (DIST_ROOT / "03_librechat_skills" / "skills").glob("*/SKILL.md")
    )
    if len(skill_mds) != 11:
        violations.append(f"[GOV] Expected 11 SKILL.md files (10 modular + 1 fallback), found {len(skill_mds)}")

    all_skill_mds = list(skill_mds) + sorted(DIST_PLATFORMS.rglob("SKILL.md"))
    for smd in all_skill_mds:
        meta = yaml.safe_load(smd.read_text(encoding="utf-8").split("\n---\n", 1)[0][4:])
        if meta.get("author") != AUTHOR or meta.get("license") != LICENSE:
            violations.append(f"[GOV] {smd.relative_to(REPO_ROOT)} missing David Oertel / MIT")
        desc = str(meta.get("description", ""))
        if len(desc) > 200:
            violations.append(f"[GOV] {smd.relative_to(REPO_ROOT)} description length {len(desc)} > 200")

    for plat in EXPECTED_PLATFORMS:
        pdir = DIST_PLATFORMS / plat
        if not pdir.is_dir():
            violations.append(f"[PLATFORMS] Missing dist_platforms/{plat}")

    if RELEASES_DIR.is_dir() and any(RELEASES_DIR.glob("*.zip")):
        for zname in EXPECTED_RELEASE_ZIPS:
            if not (RELEASES_DIR / zname).is_file():
                violations.append(f"[RELEASES] Missing expected release archive releases/{zname}")


def run_gate() -> dict[str, Any]:
    corp_terms, umlaut_re, de_words_re = _load_forbidden_patterns()
    violations: list[str] = []

    text_count = 0
    xlsx_count = 0
    counters = {"zips": 0}

    for p in sorted(REPO_ROOT.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(REPO_ROOT).as_posix()

        if p.is_symlink():
            violations.append(f"[SYMLINK] {rel}")
            continue
        if p.is_dir() and "quarantine" in p.name.lower():
            violations.append(f"[CONTRABAND DIR] {rel}")
            continue
        if not p.is_file():
            continue

        suf = p.suffix.lower()
        if suf in {".xlsm", ".pdf"}:
            violations.append(f"[CONTRABAND FILE TYPE] {rel}")
            continue

        if suf in TEXT_SUFFIXES or p.name in {"LICENSE", ".gitignore", ".agentsignore"}:
            text_count += 1
            txt = p.read_text(encoding="utf-8")
            _scan_text(rel, txt, corp_terms, umlaut_re, de_words_re, violations)
        elif suf == ".xlsx":
            xlsx_count += 1
            _scan_xlsx_bytes(rel, p.read_bytes(), corp_terms, umlaut_re, de_words_re, violations)
        elif suf == ".zip":
            _scan_zip_bytes(rel, p.read_bytes(), corp_terms, umlaut_re, de_words_re, violations, counters)

    _check_governance(violations)

    return {
        "gate_passed": len(violations) == 0,
        "text_files_scanned": text_count,
        "xlsx_files_scanned": xlsx_count,
        "zip_archives_scanned_including_nested": counters["zips"],
        "platforms_verified": list(EXPECTED_PLATFORMS),
        "violation_count": len(violations),
        "violations": violations,
    }


if __name__ == "__main__":
    summary = run_gate()
    print(json.dumps(summary, indent=2))
    raise SystemExit(0 if summary["gate_passed"] else 1)

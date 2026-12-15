#!/usr/bin/env python3
"""Hard Public-Release Cleanliness, Multi-Platform Governance & English-Only Gate (v1.5.0).

Scans 100% of text files, Excel (.xlsx) cells/properties/XML, and packaged (.zip)
archives recursively (including dist_platforms/, all 6 release ZIPs in releases/,
nested skill/toolkit ZIPs, and nested .xlsx and text members) for zero corporate/OEM/personal-name
leakage, zero German language/umlauts, zero contraband extensions/folders, flat File Search KB
(0 subdirectories), zero disallowed Python runtime dependencies, and strict MIT + agentskills.io governance.
All forbidden pattern definitions are stored Base64-encoded and decoded at runtime so this
script itself remains 100% free of forbidden tokens.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import ast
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

AUTHOR = "drgoyo"
LICENSE = "MIT"

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_ROOT = REPO_ROOT / "dist_librechat"
DIST_PLATFORMS = REPO_ROOT / "dist_platforms"
RELEASES_DIR = REPO_ROOT / "releases"

EXPECTED_PLATFORMS: tuple[str, ...] = ("librechat", "gemini", "openai", "claude", "openwebui")
EXPECTED_RELEASE_ZIPS: tuple[str, ...] = (
    "Blame_the_Process_LibreChat_v1.5.0.zip",
    "Blame_the_Process_Gemini_v1.5.0.zip",
    "Blame_the_Process_OpenAI_v1.5.0.zip",
    "Blame_the_Process_Claude_v1.5.0.zip",
    "Blame_the_Process_OpenWebUI_v1.5.0.zip",
    "Blame_the_Process_Universal_MultiPlatform_v1.5.0.zip",
)

FORBIDDEN_RUNTIME_IMPORTS = frozenset({"fitter", "pyspc", "reliability", "xlwings", "pyxll"})

FORBIDDEN_SPEC_B64 = (
    "eyJjb3JwX3N1YnN0cmluZ3MiOiBbInN0YWJpbHVzIiwgInN0YWJpbHVzZ3B0IiwgImRpc3Rfc3RhYmlsdXNn"
    "cHQiLCAic3RhYnNwZWMiLCAic3RhYi1zcGVjIiwgInN0YWJfc3BlYyIsICJzdGFiM3AiLCAic3RhYi4zcCIs"
    "ICJzcWQgMDctMjUiLCAic3EtdjA1NyIsICJzdGFiaWx1cy1jcm4iLCAiY29tcGxhaW50IHJhdGluZyBudW1i"
    "ZXIgMS5wZGYiLCAiOGRfcHJvYmxlbV9zb2x2aW5nX2Fzc2lzdGFudCIsICJzaGVybG9jayBmaXNoYm9uZXMi"
    "LCAia2F1c2Fsa2V0dGVuLWthbGxlIiwgImtvYmxlbnoiLCAid2FsbGVyc2hlaW1lciIsICJicmFzb3YiLCAi"
    "YnJhXHUwMjE5b3YiLCAiY29mbyIsICJ4eHFwIiwgInh4cWMiLCAia2FtLWFzbSIsICJidS1oZWFkIiwgImRv"
    "ZXJ0ZWwiLCAiZ2s0OTA4IiwgIjIwMjAwMDI1NyIsICI2OTMxNTgiLCAibW9pc2VzIiwgInBvd2VyaXNlIiwg"
    "ImxpZnQtby1tYXQiLCAibG9tLXgiLCAiKzQ5MjYxIiwgIkBzdGFiaWx1cyJdLCAib2VtX2FuZF9kZXB0X3Jl"
    "Z2V4IjogIlxcYihibXd8dnd8dm9sa3N3YWdlbnxhdWRpfHBvcnNjaGV8bWVyY2VkZXN8ZGFpbWxlcnxmb3Jk"
    "fHN0ZWxsYW50aXN8dG95b3RhfHRlc2xhfGJvc2NofHNjaGFlZmZsZXJ8Zm9ybWVsXFxzKmR8Zm9ybWVsXFxz"
    "KnF8Z3NcXHMqOTUwMTV8Z3NcXHMqOTUwMDR8Z3NcXHMqOTgwMDB8cS1kYXN8c3FwfHNxYylcXGIiLCAicGVy"
    "c29uYWxfbmFtZV9yZWdleCI6ICJcXGIoZGF2aWRcXHMrb2VydGVsfG9lcnRlbHxtYXhcXHMrbXVzdGVybWFu"
    "bnxlcmlrYVxccyttdXN0ZXJtYW5ufG1cXC5cXHMqc21pdGh8YVxcLlxccypsZWUpXFxiIiwgInVtbGF1dF9w"
    "YXR0ZXJuIjogIltcdTAwZTRcdTAwZjZcdTAwZmNcdTAwYzRcdTAwZDZcdTAwZGNcdTAwZGZdIiwgImdlcm1h"
    "bl9zdWJzdHJpbmdzIjogWyJbYW5nYWJlIGZlaGx0XSIsICJbd2lkZXJzcHJ1Y2hdIiwgIm5pY2h0IG51dHpl"
    "biBiZWkiXSwgImdlcm1hbl93b3JkcyI6IFsidW5kIiwgIm9kZXIiLCAibmljaHQiLCAiZlx1MDBmY3IiLCAi"
    "ZnVlciIsICJcdTAwZmNiZXIiLCAidWViZXIiLCAiZ2VtXHUwMGU0XHUwMGRmIiwgImdlbWFlc3MiLCAiUHJc"
    "dTAwZmNmdW5nIiwgIlBydWVmcGxhbiIsICJVcnNhY2hlIiwgIk1hXHUwMGRmbmFobWUiLCAiRmVobGVyIiwg"
    "IkFuaGFuZyIsICJCZXJpY2h0IiwgIkZyZWlnYWJlIiwgIldlcmtlciIsICJNaXRhcmJlaXRlcmZlaGxlciIs"
    "ICJOYWNoc2NodWx1bmciLCAiV2lzc2Vuc2Jhc2lzIiwgIlNjaGljaHQiLCAiS3VuZGUiLCAiTGllZmVyYW50"
    "IiwgIndpcmQiLCAid2VyZGVuIiwgIlBmbGljaHQiLCAiSGlud2VpcyIsICJFcmdlYm5pcyIsICJBdXN3ZXJ0"
    "dW5nIiwgIlN0XHUwMGZjY2t6YWhsIiwgIk1lbmdlIiwgIlNjaGFkdGVpbGFuYWx5c2UiLCAiRm9ybWVsIiwg"
    "IktvbXBlbmRpdW0iLCAiTGllZ2VuYmxlaWJlciJdfQ=="
)

TEXT_SUFFIXES = frozenset({".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt", ".xml", ".rels"})
SKIP_DIRS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache"})
EXCEL_ERROR_TOKENS = ("#NAME?", "#REF!", "#VALUE!", "#DIV/0!", "#N/A")


def load_forbidden_patterns() -> dict[str, Any]:
    raw = json.loads(base64.b64decode(FORBIDDEN_SPEC_B64).decode("utf-8"))
    return {
        "corp_substrings": [t.lower() for t in raw["corp_substrings"]],
        "oem_re": re.compile(raw["oem_and_dept_regex"], re.IGNORECASE),
        "name_re": re.compile(raw["personal_name_regex"], re.IGNORECASE),
        "umlaut_re": re.compile(raw["umlaut_pattern"]),
        "de_substrings": [t.lower() for t in raw["german_substrings"]],
        "de_words_re": re.compile(
            r"\b(" + "|".join(re.escape(w) for w in raw["german_words"]) + r")\b",
            re.IGNORECASE,
        ),
    }


def scan_text(label: str, text: str, patterns: dict[str, Any], violations: list[str]) -> None:
    low = text.lower()
    for term in patterns["corp_substrings"]:
        if term in low:
            violations.append(f"[CORP/INTERNAL] {label}: matched '{term}'")
    oem_m = patterns["oem_re"].search(text)
    if oem_m:
        violations.append(f"[OEM/DEPT BRAND] {label}: matched '{oem_m.group(0)}'")
    name_m = patterns["name_re"].search(text)
    if name_m:
        violations.append(f"[PERSONAL NAME] {label}: matched '{name_m.group(0)}'")
    um = patterns["umlaut_re"].search(text)
    if um:
        violations.append(f"[NON-ENGLISH UMLAUT] {label}: found '{um.group(0)}'")
    for sub in patterns["de_substrings"]:
        if sub in low:
            violations.append(f"[NON-ENGLISH PHRASE] {label}: matched '{sub}'")
    dm = patterns["de_words_re"].search(text)
    if dm:
        violations.append(f"[NON-ENGLISH WORD] {label}: found '{dm.group(0)}'")


def scan_xlsx_bytes(
    label: str,
    data: bytes,
    patterns: dict[str, Any],
    violations: list[str],
) -> None:
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            violations.append(f"[XLSX CRC] {label}: corrupt entry {bad}")
        for member in zf.namelist():
            if member.endswith((".xml", ".rels")):
                xml_txt = zf.read(member).decode("utf-8", errors="ignore")
                scan_text(f"{label}::{member}", xml_txt, patterns, violations)

    for data_only in (False, True):
        wb = openpyxl.load_workbook(io.BytesIO(data), keep_vba=False, data_only=data_only)
        props = wb.properties
        for pfield in (props.title, props.subject, props.creator, props.keywords, props.description, props.lastModifiedBy):
            if pfield:
                scan_text(f"{label}::props", str(pfield), patterns, violations)
        for sname in wb.sheetnames:
            scan_text(f"{label}::sheet({sname})", sname, patterns, violations)
            ws = wb[sname]
            for row in ws.iter_rows():
                for cell in row:
                    val = cell.value
                    if val is None:
                        continue
                    sval = str(val)
                    scan_text(f"{label}::{sname}!{cell.coordinate}", sval, patterns, violations)
                    if any(err in sval for err in EXCEL_ERROR_TOKENS):
                        violations.append(f"[XLSX FORMULA ERROR] {label}::{sname}!{cell.coordinate} -> {sval}")
        wb.close()


def scan_zip_bytes(
    label: str,
    data: bytes,
    patterns: dict[str, Any],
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
                scan_text(
                    f"{label}::{mname}",
                    mbytes.decode("utf-8", errors="ignore"),
                    patterns,
                    violations,
                )
            elif msuf == ".xlsx":
                scan_xlsx_bytes(f"{label}::{mname}", mbytes, patterns, violations)
            elif msuf == ".zip":
                scan_zip_bytes(
                    f"{label}::{mname}",
                    mbytes,
                    patterns,
                    violations,
                    counters,
                    depth=depth + 1,
                )


def _check_skill_python_ast(violations: list[str]) -> None:
    scripts_dir = DIST_ROOT / "03_librechat_skills" / "scripts"
    for py_file in sorted(scripts_dir.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_RUNTIME_IMPORTS:
                        violations.append(f"[DISALLOWED IMPORT] {py_file.name}: {top}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top in FORBIDDEN_RUNTIME_IMPORTS:
                    violations.append(f"[DISALLOWED IMPORT] {py_file.name}: {top}")


def _check_governance(violations: list[str]) -> None:
    pyproject_meta = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if not any(a.get("name") == AUTHOR for a in pyproject_meta.get("authors", [])):
        violations.append(f"[GOV] pyproject.toml missing {AUTHOR}")
    if pyproject_meta.get("license", {}).get("text") != LICENSE:
        violations.append("[GOV] pyproject.toml license != MIT")

    for lic_path in (REPO_ROOT / "LICENSE", DIST_ROOT / "LICENSE"):
        txt = lic_path.read_text(encoding="utf-8") if lic_path.is_file() else ""
        if "MIT License" not in txt or AUTHOR not in txt:
            violations.append(f"[GOV] Invalid LICENSE at {lic_path.relative_to(REPO_ROOT)}")

    kb_root = DIST_ROOT / "02_file_search_kb"
    kb_subdirs = [p.name for p in kb_root.iterdir() if p.is_dir()]
    if kb_subdirs:
        violations.append(f"[FLAT KB] Subdirectories forbidden in 02_file_search_kb: {kb_subdirs}")
    kb_mds = sorted(kb_root.glob("*.md"))
    if len(kb_mds) != 24:
        violations.append(f"[FLAT KB] Expected 24 flat KB Markdown files, found {len(kb_mds)}")

    prompt_path = DIST_ROOT / "01_prompts" / "00_main_blame_the_process_system_prompt.md"
    fm_txt = prompt_path.read_text(encoding="utf-8").split("\n---\n", 1)[0][4:]
    pm = yaml.safe_load(fm_txt)
    if pm.get("author") != AUTHOR or pm.get("license") != LICENSE:
        violations.append("[GOV] System prompt frontmatter missing author/license")

    skill_mds = [DIST_ROOT / "03_librechat_skills" / "SKILL.md"] + sorted(
        (DIST_ROOT / "03_librechat_skills" / "skills").glob("*/SKILL.md")
    )
    if len(skill_mds) != 12:
        violations.append(f"[GOV] Expected 12 SKILL.md files (11 modular + 1 fallback), found {len(skill_mds)}")

    all_skill_mds = list(skill_mds)
    if DIST_PLATFORMS.is_dir():
        all_skill_mds.extend(sorted(DIST_PLATFORMS.rglob("SKILL.md")))
    for smd in all_skill_mds:
        meta = yaml.safe_load(smd.read_text(encoding="utf-8").split("\n---\n", 1)[0][4:])
        if meta.get("author") != AUTHOR or meta.get("license") != LICENSE:
            violations.append(f"[GOV] {smd.relative_to(REPO_ROOT)} missing {AUTHOR} / MIT")
        desc = str(meta.get("description", ""))
        if len(desc) > 200:
            violations.append(f"[GOV] {smd.relative_to(REPO_ROOT)} description length {len(desc)} > 200")
        if "do not use for" not in desc.lower():
            violations.append(f"[GOV] {smd.relative_to(REPO_ROOT)} description missing 'Do not use for...'")

    _check_skill_python_ast(violations)

    for plat in EXPECTED_PLATFORMS:
        pdir = DIST_PLATFORMS / plat
        if not pdir.is_dir():
            violations.append(f"[PLATFORMS] Missing dist_platforms/{plat}")

    if RELEASES_DIR.is_dir() and any(RELEASES_DIR.glob("*.zip")):
        for zname in EXPECTED_RELEASE_ZIPS:
            if not (RELEASES_DIR / zname).is_file():
                violations.append(f"[RELEASES] Missing expected release archive releases/{zname}")


def run_gate() -> dict[str, Any]:
    patterns = load_forbidden_patterns()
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
            scan_text(rel, txt, patterns, violations)
        elif suf == ".xlsx":
            xlsx_count += 1
            scan_xlsx_bytes(rel, p.read_bytes(), patterns, violations)
        elif suf == ".zip":
            scan_zip_bytes(rel, p.read_bytes(), patterns, violations, counters)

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

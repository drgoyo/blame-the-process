#!/usr/bin/env python3
"""Deterministic Validator for Flat `dist_librechat/02_file_search_kb/` (Author: drgoyo, License: MIT).

Verifies across all curated Markdown KB files:
- Flat single-folder layout (`0` subdirectories, unique two-digit numeric prefixes)
- Valid UTF-8 with 0 control characters and 0 mojibake sequences
- Valid YAML frontmatter containing author == 'drgoyo', license == 'MIT', tier, standards, last_audited, retrieval_tags
- pgvector chunk compliance (strictly `<= 1,800` chars per `##` section; fails on warnings or errors)
Writes validation report to `_knowledge_synthesis/kb_validation_report.json`.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import json
import re
from pathlib import Path
from typing import Any

import yaml

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
KB_ROOT = WORKSPACE_ROOT / "dist_librechat" / "02_file_search_kb"
OUT_REPORT = WORKSPACE_ROOT / "_knowledge_synthesis" / "kb_validation_report.json"

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
PREFIX_RE = re.compile(r"^(\d{2})_[a-z0-9_]+\.md$")
MOJIBAKE_MARKERS = ("\ufffd", "Ã")


def validate_kb() -> dict[str, Any]:
    subdirs = sorted(p.relative_to(KB_ROOT).as_posix() for p in KB_ROOT.iterdir() if p.is_dir())
    md_files = sorted(KB_ROOT.rglob("*.md"))
    results: list[dict[str, Any]] = []
    global_max = 0
    total_warnings = 0
    total_chars = 0
    total_sections = 0
    passed = 0
    failed = 0
    seen_prefixes: dict[str, str] = {}

    for p in md_files:
        rel = p.relative_to(KB_ROOT).as_posix()
        txt = p.read_text(encoding="utf-8")
        total_chars += len(txt)
        errors: list[str] = []
        warnings: list[str] = []

        if "/" in rel:
            errors.append(f"Subdirectory path forbidden in flat KB: {rel}")
        pm = PREFIX_RE.match(p.name)
        if not pm:
            errors.append(f"Filename does not match two-digit prefix convention: {p.name}")
        else:
            pref = pm.group(1)
            if pref in seen_prefixes:
                errors.append(f"Duplicate numeric prefix {pref} with {seen_prefixes[pref]}")
            seen_prefixes[pref] = p.name

        if CONTROL_CHAR_RE.search(txt):
            errors.append("Contains ASCII control characters")
        if any(m in txt for m in MOJIBAKE_MARKERS):
            errors.append("Contains mojibake / replacement character")

        fm_m = FRONTMATTER_RE.match(txt)
        if not fm_m:
            errors.append("Missing YAML frontmatter")
            body = txt
        else:
            fm = yaml.safe_load(fm_m.group(1)) or {}
            body = txt[fm_m.end() :]
            for k in ("author", "license", "tier", "standards", "last_audited", "retrieval_tags"):
                if not fm.get(k):
                    errors.append(f"Frontmatter missing '{k}'")
            if fm.get("author") != "drgoyo":
                errors.append(f"Expected author 'drgoyo', got {fm.get('author')!r}")
            if fm.get("license") != "MIT":
                errors.append(f"Expected license 'MIT', got {fm.get('license')!r}")

        sections = re.split(r"(?m)^(?=##\s+)", body.strip())
        sec_lengths = [len(s.strip()) for s in sections if s.strip().startswith("## ")]
        total_sections += len(sec_lengths)
        max_sec = max(sec_lengths) if sec_lengths else len(body.strip())
        global_max = max(global_max, max_sec)
        for idx, slen in enumerate(sec_lengths, start=1):
            if slen > 1800:
                warnings.append(f"Section {idx} exceeds 1800 chars ({slen})")

        total_warnings += len(warnings)
        ok = len(errors) == 0 and len(warnings) == 0
        if ok:
            passed += 1
        else:
            failed += 1
        results.append(
            {
                "path": rel,
                "chars": len(txt),
                "section_count": len(sec_lengths),
                "max_section_chars": max_sec,
                "errors": errors,
                "warnings": warnings,
                "status": "PASS" if ok else "FAIL",
            }
        )

    report = {
        "author": "drgoyo",
        "license": "MIT",
        "flat_layout_verified": len(subdirs) == 0,
        "subdirectories_count": len(subdirs),
        "subdirectories": subdirs,
        "summary": {
            "files_checked": len(md_files),
            "files_passed": passed,
            "files_failed": failed,
            "subdirectories_count": len(subdirs),
            "total_chars": total_chars,
            "total_sections": total_sections,
            "total_warnings": total_warnings,
            "global_max_section_chars": global_max,
        },
        "files": results,
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(
        f"[Validator] Checked {len(md_files)} flat KB files (subdirs={len(subdirs)}) | Passed: {passed} | "
        f"Failed: {failed} | Warnings (> 1800 chars): {total_warnings} | Global max section: {global_max} chars"
    )
    return report


def main() -> int:
    rep = validate_kb()
    s = rep["summary"]
    return 0 if (rep["flat_layout_verified"] and s["files_failed"] == 0 and s["files_checked"] > 0 and s["total_warnings"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

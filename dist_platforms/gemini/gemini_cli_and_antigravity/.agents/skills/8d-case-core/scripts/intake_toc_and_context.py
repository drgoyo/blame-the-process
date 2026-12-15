#!/usr/bin/env python3
"""Universal 100% File Intake, PDF Topological TOC Sync, Two-Pass Navigation Map & Inventory Engine.

Supports `.pdf`, `.xlsx`, `.csv`, `.docx`, `.md`, `.txt`, `.eml`, and images (`.png`, `.jpg`,
`.jpeg`, `.webp`) using ONLY the pre-installed LibreChat ClickHouse Code Interpreter sandbox stack
(`pypdf`, `openpyxl`, `python-docx`, `Pillow`, and Python standard library).

Guarantees:
- Never overwrites or mutates the original source upload.
- Full physical-vs-logical PDF page topological sync (`offset_map`, `[p.N]` / `[p.N|pdf:M]` anchors,
  `ghost_pages` outside TOC boundaries, and `ocr_required_pages` for `< 50` alphanumeric chars/page).
- 100% multi-sheet `.xlsx` (visible, hidden, veryHidden) & `.csv` chunking (`sheet:<name>:rows_A_B`).
- 100% `.docx` / `.md` / `.txt` / `.eml` section, table, and header extraction.
- Image registration as `PENDING_VISION` for mandatory `8d-multimodal-vision-inspector` follow-up.
- Two-Pass embedded Navigation Map (`<!-- NAV_MAP_START -->` ... `<!-- NAV_MAP_END -->`) with
  verified 1-indexed `Lstart-Lend` pointers, plus `<src_id>_nav.md` sidecar for >150 pages or >1.8 MiB.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import email
import hashlib
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone
from email import policy
from pathlib import Path
from typing import Any

import docx
import openpyxl
from PIL import Image
from pypdf import PdfReader

AUTHOR = "David Oertel"
LICENSE = "MIT"
__author__ = AUTHOR
__license__ = LICENSE

EXCEL_ERRORS = ("#NAME?", "#REF!", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!")
IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
SIDECAR_PAGE_THRESHOLD = 150
SIDECAR_BYTE_THRESHOLD = int(1.8 * 1024 * 1024)  # 1.8 MiB

DECIMAL_HEADING_RE = re.compile(r"^\s*(\d+(?:\.\d+){0,4})\.?\s+([^\n\r]{2,120})\s*$")
MD_HEADING_RE = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*$")
KEYWORD_HEADING_RE = re.compile(
    r"^\s*((?:D[0-8]|Section|Chapter|Appendix|Addendum|Attachment|Supplement)\b[^\n\r]{0,100})\s*$",
    re.I,
)
TOC_TITLE_RE = re.compile(r"^\s*(?:table\s+of\s+contents|contents)\s*$", re.I)
TOC_LINE_RE = re.compile(
    r"^\s*(?:(\d+(?:\.\d+)*)\.?\s+)?([A-Za-z][^\n\r.]{2,90}?)\s*(?:\.{2,}|\s{2,}|[-\u2013]\s*p\.?\s*)(\d{1,4})(?:\s*[-\u2013]\s*(\d{1,4}))?\s*$"
)
PAGE_NUM_LINE_RE = re.compile(
    r"^\s*(?:(?:page|pg\.|p\.)\s*(\d{1,4})(?:\s*(?:/|of)\s*\d{1,4})?|[-\u2013\u2014]\s*(\d{1,4})\s*[-\u2013\u2014]|(\d{1,4})\s*(?:/|of)\s*\d{1,4})\s*$",
    re.I,
)
NUMERIC_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:[\u00b1]|(?:\+/-))?-?\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?%?(?![A-Za-z0-9_])"
)


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sanitize_text(text: str) -> str:
    """Remove NUL bytes and normalize line endings without altering numeric or textual content."""
    return text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")


def extract_numeric_tokens(text: str) -> list[str]:
    """Extract canonical numeric tokens (numbers, decimals, negatives, tolerances, percentages)."""
    cleaned = sanitize_text(text)
    return [m.group(0) for m in NUMERIC_TOKEN_RE.finditer(cleaned)]


def format_xlsx_cell(val_formula: Any, val_cached: Any) -> str:
    """Canonical representation of an Excel cell preserving both cached value and formula."""
    if isinstance(val_formula, str) and val_formula.startswith("="):
        f_clean = sanitize_text(val_formula).replace("\n", " ").strip()
        if val_cached is not None and str(val_cached) != "":
            v_clean = sanitize_text(str(val_cached)).replace("\n", " ").strip()
            return f"{v_clean} [formula: {f_clean}]"
        return f"[formula: {f_clean}]"
    raw = val_cached if val_cached is not None else val_formula
    if raw is None:
        return ""
    return sanitize_text(str(raw)).replace("\n", " ").strip()


def _escape_gfm_cell(val: str) -> str:
    return val.replace("|", "\\|").replace("\n", " ").strip()


def _render_gfm_table(rows: list[list[str]]) -> list[str]:
    if not rows:
        return []
    width = max(len(r) for r in rows)
    padded = [r + [""] * (width - len(r)) for r in rows]
    hdr = "| " + " | ".join(_escape_gfm_cell(c) for c in padded[0]) + " |"
    sep = "| " + " | ".join("---" for _ in range(width)) + " |"
    body = ["| " + " | ".join(_escape_gfm_cell(c) for c in r) + " |" for r in padded[1:]]
    return [hdr, sep, *body]


def _extract_pdf_outline(reader: PdfReader) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []

    def _walk(items: Any, level: int = 1) -> None:
        if not items:
            return
        for item in items:
            if isinstance(item, list):
                _walk(item, level + 1)
            else:
                try:
                    pno = reader.get_destination_page_number(item)
                    title = sanitize_text(str(getattr(item, "title", "") or "")).strip()
                    if pno is not None and title:
                        entries.append(
                            {
                                "title": title,
                                "level": level,
                                "physical_page": int(pno) + 1,
                            }
                        )
                except Exception:
                    continue

    try:
        _walk(reader.outline, 1)
    except Exception:
        pass
    return entries


def _detect_page_logical_number(lines: list[str]) -> int | None:
    nonempty = [ln.strip() for ln in lines if ln.strip()]
    candidates = nonempty[:3] + nonempty[-3:] if len(nonempty) > 3 else nonempty
    for ln in reversed(candidates):
        m = PAGE_NUM_LINE_RE.match(ln)
        if m:
            grp = m.group(1) or m.group(2) or m.group(3)
            if grp:
                return int(grp)
    return None


def _parse_pdf_units(path: Path) -> dict[str, Any]:
    reader = PdfReader(str(path))
    total_pages = len(reader.pages)
    outline = _extract_pdf_outline(reader)

    page_texts: dict[int, str] = {}
    page_lines: dict[int, list[str]] = {}
    explicit_logical: dict[int, int] = {}
    ocr_required_pages: list[int] = []
    toc_self_pages: set[int] = set()
    intext_toc: list[dict[str, Any]] = []
    page_headings: dict[int, list[dict[str, Any]]] = {}

    for pno in range(1, total_pages + 1):
        raw_txt = sanitize_text(reader.pages[pno - 1].extract_text() or "")
        page_texts[pno] = raw_txt
        lines = raw_txt.split("\n")
        page_lines[pno] = lines

        alnum = sum(1 for ch in raw_txt if ch.isalnum())
        if alnum < 50:
            ocr_required_pages.append(pno)

        lnum = _detect_page_logical_number(lines)
        if lnum is not None:
            explicit_logical[pno] = lnum

        has_toc_banner = any(TOC_TITLE_RE.match(ln.strip()) for ln in lines[:10])
        matched_toc_lines = []
        for ln in lines:
            tm = TOC_LINE_RE.match(ln)
            if tm:
                matched_toc_lines.append(
                    {
                        "number": tm.group(1) or "",
                        "title": tm.group(2).strip(),
                        "logical_start": int(tm.group(3)),
                        "logical_end": int(tm.group(4)) if tm.group(4) else None,
                        "toc_physical_page": pno,
                    }
                )
        if has_toc_banner or len(matched_toc_lines) >= 2:
            toc_self_pages.add(pno)
            intext_toc.extend(matched_toc_lines)

        if pno not in toc_self_pages:
            h_list: list[dict[str, Any]] = []
            for ln in lines:
                s = ln.strip()
                if not s or PAGE_NUM_LINE_RE.match(s):
                    continue
                dm = DECIMAL_HEADING_RE.match(s)
                if dm and not TOC_LINE_RE.match(s):
                    num_str, h_title = dm.group(1), dm.group(2).strip()
                    if any(ch.isalpha() for ch in h_title):
                        lvl = num_str.count(".") + 1
                        h_list.append(
                            {
                                "number": num_str,
                                "title": f"{num_str} {h_title}",
                                "raw_title": h_title,
                                "level": lvl,
                            }
                        )
                        continue
                km = KEYWORD_HEADING_RE.match(s)
                if km and len(s) <= 100:
                    h_list.append(
                        {
                            "number": "",
                            "title": km.group(1).strip(),
                            "raw_title": km.group(1).strip(),
                            "level": 1,
                        }
                    )
            page_headings[pno] = h_list

    observed_deltas: list[int] = []
    for pno, lno in explicit_logical.items():
        if pno not in toc_self_pages:
            observed_deltas.append(pno - lno)

    for te in intext_toc:
        t_low = te["title"].lower()
        for pno, h_list in page_headings.items():
            if any(t_low in h["title"].lower() or h["raw_title"].lower() in t_low for h in h_list):
                observed_deltas.append(pno - te["logical_start"])
                break

    dominant_delta = Counter(observed_deltas).most_common(1)[0][0] if observed_deltas else 0

    physical_to_logical: dict[str, int | None] = {}
    logical_to_physical: dict[str, int] = {}
    for pno in range(1, total_pages + 1):
        if pno in explicit_logical:
            lp = explicit_logical[pno]
        elif dominant_delta != 0:
            inferred = pno - dominant_delta
            lp = inferred if (inferred >= 1 and pno not in toc_self_pages) else None
        else:
            lp = pno
        physical_to_logical[str(pno)] = lp
        if lp is not None and str(lp) not in logical_to_physical:
            logical_to_physical[str(lp)] = pno

    toc_hierarchy: list[dict[str, Any]] = []
    covered_physical_pages: set[int] = set(toc_self_pages)

    if outline:
        sorted_ol = sorted(outline, key=lambda x: x["physical_page"])
        ol_titles_low = {e["title"].lower() for e in sorted_ol}
        for idx, item in enumerate(sorted_ol):
            start_p = item["physical_page"]
            next_p = sorted_ol[idx + 1]["physical_page"] - 1 if idx + 1 < len(sorted_ol) else total_pages
            end_p = max(start_p, next_p)
            if idx + 1 == len(sorted_ol):
                actual_end = start_p
                for cand_p in range(start_p + 1, total_pages + 1):
                    cand_heads = page_headings.get(cand_p, [])
                    has_unlisted_top = any(
                        h["level"] == 1
                        and not any(h["raw_title"].lower() in ot or ot in h["title"].lower() for ot in ol_titles_low)
                        for h in cand_heads
                    )
                    unnumbered_outlier = (
                        bool(explicit_logical)
                        and cand_p not in explicit_logical
                        and (cand_p in ocr_required_pages or has_unlisted_top or not page_texts[cand_p].strip())
                    )
                    if has_unlisted_top or unnumbered_outlier:
                        break
                    actual_end = cand_p
                end_p = actual_end

            for cp in range(start_p, end_p + 1):
                covered_physical_pages.add(cp)
            sec_id = f"SEC-{idx + 1:02d}"
            toc_hierarchy.append(
                {
                    "sec_id": sec_id,
                    "level": item["level"],
                    "title": item["title"],
                    "physical_page_start": start_p,
                    "physical_page_end": end_p,
                    "logical_page_start": physical_to_logical.get(str(start_p)),
                    "unit_ids": [f"pdf:page_{p}" for p in range(start_p, end_p + 1)],
                }
            )
    elif intext_toc:
        toc_titles_low = {te["title"].lower() for te in intext_toc}
        resolved_starts: list[tuple[int, dict[str, Any]]] = []
        for te in intext_toc:
            p_start = logical_to_physical.get(str(te["logical_start"]), te["logical_start"] + dominant_delta)
            p_start = max(1, min(total_pages, p_start))
            resolved_starts.append((p_start, te))
        resolved_starts.sort(key=lambda x: x[0])

        for idx, (start_p, te) in enumerate(resolved_starts):
            if te["logical_end"] is not None:
                end_p = min(total_pages, max(start_p, te["logical_end"] + dominant_delta))
            elif idx + 1 < len(resolved_starts):
                end_p = max(start_p, resolved_starts[idx + 1][0] - 1)
            else:
                actual_end = start_p
                for cand_p in range(start_p + 1, total_pages + 1):
                    cand_heads = page_headings.get(cand_p, [])
                    has_unlisted_top = any(
                        h["level"] == 1
                        and not any(h["raw_title"].lower() in tt or tt in h["title"].lower() for tt in toc_titles_low)
                        for h in cand_heads
                    )
                    unnumbered_outlier = bool(explicit_logical) and cand_p not in explicit_logical
                    if has_unlisted_top or unnumbered_outlier:
                        break
                    actual_end = cand_p
                end_p = actual_end

            for cp in range(start_p, end_p + 1):
                covered_physical_pages.add(cp)
            sec_id = f"SEC-{idx + 1:02d}"
            toc_hierarchy.append(
                {
                    "sec_id": sec_id,
                    "level": te["number"].count(".") + 1 if te["number"] else 1,
                    "title": f"{te['number']} {te['title']}".strip(),
                    "physical_page_start": start_p,
                    "physical_page_end": end_p,
                    "logical_page_start": te["logical_start"],
                    "unit_ids": [f"pdf:page_{p}" for p in range(start_p, end_p + 1)],
                }
            )
    else:
        covered_physical_pages = set(range(1, total_pages + 1))
        sec_counter = 0
        for pno in range(1, total_pages + 1):
            for h in page_headings.get(pno, []):
                sec_counter += 1
                toc_hierarchy.append(
                    {
                        "sec_id": f"SEC-{sec_counter:02d}",
                        "level": h["level"],
                        "title": h["title"],
                        "physical_page_start": pno,
                        "physical_page_end": pno,
                        "logical_page_start": physical_to_logical.get(str(pno)),
                        "unit_ids": [f"pdf:page_{pno}"],
                    }
                )

    ghost_pages = sorted(p for p in range(1, total_pages + 1) if p not in covered_physical_pages)

    units: list[dict[str, Any]] = []
    for pno in range(1, total_pages + 1):
        lp = physical_to_logical.get(str(pno))
        if lp is not None and (lp != pno or dominant_delta != 0):
            anchor = f"[p.{lp}|pdf:{pno}]"
        elif lp is not None:
            anchor = f"[p.{lp}]"
        else:
            anchor = f"[p.unnumbered|pdf:{pno}]"

        flags: list[str] = []
        if pno in ghost_pages:
            flags.append("GHOST_PAGE")
        if pno in ocr_required_pages:
            flags.append("OCR_OR_VISION_REQUIRED")
        if "|" in page_texts[pno] or "\t" in page_texts[pno]:
            flags.append("HAS_TABULAR_TEXT")

        h_titles = [h["title"] for h in page_headings.get(pno, [])]
        title = h_titles[0] if h_titles else ("Table of Contents" if pno in toc_self_pages else f"Physical Page {pno}")
        body_lines = page_texts[pno].split("\n") if page_texts[pno] else [""]
        if pno in ocr_required_pages:
            body_lines.append("<!-- FLAG: OCR_OR_VISION_REQUIRED (<50 alnum chars) -->")

        units.append(
            {
                "unit_id": f"pdf:page_{pno}",
                "title": title,
                "locator": anchor,
                "physical_page": pno,
                "logical_page": lp,
                "anchor": anchor,
                "flags": flags,
                "header_line": f"## [UNIT:pdf:page_{pno}] {anchor} {title}" + (f" [{' | '.join(flags)}]" if flags else ""),
                "content_lines": body_lines,
            }
        )

    return {
        "file_type": "pdf",
        "total_physical_units": total_pages,
        "offset_map": {
            "dominant_delta_offset": dominant_delta,
            "physical_to_logical": physical_to_logical,
            "logical_to_physical": logical_to_physical,
        },
        "toc_hierarchy": toc_hierarchy,
        "ghost_pages": ghost_pages,
        "ocr_required_pages": ocr_required_pages,
        "sheets_metadata": [],
        "units": units,
    }


def _parse_xlsx_units(path: Path, chunk_rows: int = 200) -> dict[str, Any]:
    wb_f = openpyxl.load_workbook(path, keep_vba=False, data_only=False)
    wb_v = openpyxl.load_workbook(path, keep_vba=False, data_only=True)
    sheets_meta: list[dict[str, Any]] = []
    toc_hierarchy: list[dict[str, Any]] = []
    units: list[dict[str, Any]] = []

    try:
        for s_idx, sname in enumerate(wb_f.sheetnames, start=1):
            ws_f = wb_f[sname]
            ws_v = wb_v[sname]
            state = str(ws_f.sheet_state)
            max_r = max(ws_f.max_row or 1, 1)
            max_c = max(ws_f.max_column or 1, 1)

            all_rows: list[list[str]] = []
            nonempty_row_indices: list[int] = []
            formulas: list[dict[str, str]] = []
            formula_errors: list[dict[str, str]] = []

            for r in range(1, max_r + 1):
                row_vals: list[str] = []
                has_val = False
                for c in range(1, max_c + 1):
                    cell_f = ws_f.cell(r, c)
                    cell_v = ws_v.cell(r, c)
                    vf, vv = cell_f.value, cell_v.value
                    if isinstance(vf, str) and vf.startswith("="):
                        formulas.append({"cell": cell_f.coordinate, "formula": sanitize_text(vf)})
                    for candidate in (vf, vv):
                        if isinstance(candidate, str) and any(err in candidate for err in EXCEL_ERRORS):
                            formula_errors.append({"cell": cell_f.coordinate, "error": sanitize_text(candidate)})
                            break
                    rendered = format_xlsx_cell(vf, vv)
                    if rendered != "":
                        has_val = True
                    row_vals.append(rendered)
                all_rows.append(row_vals)
                if has_val:
                    nonempty_row_indices.append(r)

            effective_max_r = max(nonempty_row_indices) if nonempty_row_indices else 1
            trimmed_rows = all_rows[:effective_max_r]

            schema_cols: list[str] = []
            if nonempty_row_indices:
                first_r = trimmed_rows[nonempty_row_indices[0] - 1]
                schema_cols = [c if c else f"Col_{i + 1}" for i, c in enumerate(first_r)]
            else:
                schema_cols = ["Empty_Sheet"]

            sheet_unit_ids: list[str] = []
            for start_r in range(1, effective_max_r + 1, chunk_rows):
                end_r = min(effective_max_r, start_r + chunk_rows - 1)
                uid = f"sheet:{sname}:rows_{start_r}_{end_r}"
                sheet_unit_ids.append(uid)
                slice_rows = trimmed_rows[start_r - 1 : end_r]

                flags = ["TABLE"]
                if state != "visible":
                    flags.append(f"HIDDEN_SHEET:{state}")
                if formula_errors:
                    flags.append("FORMULA_ERROR")

                if any(any(cell != "" for cell in r) for r in slice_rows):
                    md_table = _render_gfm_table(slice_rows)
                else:
                    md_table = ["<!-- EMPTY_ROW_RANGE -->"]

                units.append(
                    {
                        "unit_id": uid,
                        "title": f"Sheet '{sname}' ({state}) Rows {start_r}-{end_r}",
                        "locator": f"sheet:{sname}:{start_r}-{end_r}",
                        "sheet_name": sname,
                        "sheet_state": state,
                        "row_start": start_r,
                        "row_end": end_r,
                        "flags": flags,
                        "header_line": f"## [UNIT:{uid}] Sheet: {sname} [state={state}] (Rows {start_r}-{end_r})",
                        "content_lines": md_table,
                    }
                )

            sheets_meta.append(
                {
                    "sheet_name": sname,
                    "visibility": state,
                    "total_rows": effective_max_r,
                    "nonempty_rows": len(nonempty_row_indices),
                    "column_count": max_c,
                    "columns_schema": schema_cols,
                    "formula_count": len(formulas),
                    "formula_error_count": len(formula_errors),
                    "formula_errors": formula_errors,
                    "unit_ids": sheet_unit_ids,
                }
            )
            toc_hierarchy.append(
                {
                    "sec_id": f"SEC-{s_idx:02d}",
                    "level": 1,
                    "title": f"Sheet: {sname} ({state})",
                    "sheet_name": sname,
                    "visibility": state,
                    "unit_ids": sheet_unit_ids,
                }
            )
    finally:
        wb_f.close()
        wb_v.close()

    return {
        "file_type": "xlsx",
        "total_physical_units": len(units),
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": toc_hierarchy,
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": sheets_meta,
        "units": units,
    }


def _parse_csv_units(path: Path, chunk_rows: int = 200) -> dict[str, Any]:
    raw = sanitize_text(path.read_text(encoding="utf-8", errors="replace"))
    sample = raw[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delim = dialect.delimiter
    except Exception:
        delim = ";" if sample.count(";") > sample.count(",") else ","

    rows = [[sanitize_text(c) for c in r] for r in csv.reader(io.StringIO(raw), delimiter=delim)]
    if not rows:
        rows = [[""]]

    total_r = len(rows)
    schema = [c if c else f"Col_{i + 1}" for i, c in enumerate(rows[0])]
    units: list[dict[str, Any]] = []
    unit_ids: list[str] = []

    for start_r in range(1, total_r + 1, chunk_rows):
        end_r = min(total_r, start_r + chunk_rows - 1)
        uid = f"sheet:csv:rows_{start_r}_{end_r}"
        unit_ids.append(uid)
        chunk = rows[start_r - 1 : end_r]
        table_lines = _render_gfm_table(chunk) if any(any(c for c in r) for r in chunk) else ["<!-- EMPTY_CSV -->"]
        units.append(
            {
                "unit_id": uid,
                "title": f"CSV Rows {start_r}-{end_r}",
                "locator": f"sheet:csv:{start_r}-{end_r}",
                "sheet_name": "csv",
                "sheet_state": "visible",
                "row_start": start_r,
                "row_end": end_r,
                "flags": ["TABLE"],
                "header_line": f"## [UNIT:{uid}] CSV Table (Rows {start_r}-{end_r})",
                "content_lines": table_lines,
            }
        )

    return {
        "file_type": "csv",
        "total_physical_units": len(units),
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": [{"sec_id": "SEC-01", "level": 1, "title": "CSV Dataset", "unit_ids": unit_ids}],
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": [
            {
                "sheet_name": "csv",
                "visibility": "visible",
                "total_rows": total_r,
                "nonempty_rows": sum(1 for r in rows if any(c.strip() for c in r)),
                "column_count": len(schema),
                "columns_schema": schema,
                "formula_count": 0,
                "formula_error_count": 0,
                "formula_errors": [],
                "unit_ids": unit_ids,
            }
        ],
        "units": units,
    }


def _parse_docx_units(path: Path) -> dict[str, Any]:
    document = docx.Document(str(path))
    sections: list[dict[str, Any]] = []
    cur_title = "Document Preamble"
    cur_level = 1
    cur_lines: list[str] = []
    cur_has_table = False

    def _flush() -> None:
        nonlocal cur_lines, cur_has_table
        if not cur_lines and sections:
            return
        idx = len(sections) + 1
        uid = f"docx:sec_{idx:02d}"
        flags = ["TABLE"] if cur_has_table else []
        sections.append(
            {
                "unit_id": uid,
                "sec_id": f"SEC-{idx:02d}",
                "level": cur_level,
                "title": cur_title,
                "locator": uid,
                "flags": flags,
                "header_line": f"## [UNIT:{uid}] {cur_title}",
                "content_lines": cur_lines if cur_lines else [""],
            }
        )
        cur_lines = []
        cur_has_table = False

    for block in document.iter_inner_content():
        if hasattr(block, "style") and hasattr(block, "text"):
            txt = sanitize_text(block.text).strip()
            if not txt:
                continue
            sname = str(getattr(block.style, "name", "") or "")
            if sname.lower().startswith("heading"):
                if cur_lines:
                    _flush()
                digits = "".join(ch for ch in sname if ch.isdigit())
                cur_level = int(digits) if digits else 1
                cur_title = txt
                cur_lines = [txt]
            else:
                cur_lines.append(txt)
        elif hasattr(block, "rows"):
            t_rows = [
                [sanitize_text(cell.text).replace("\n", " ").strip() for cell in row.cells]
                for row in block.rows
            ]
            if t_rows:
                cur_has_table = True
                cur_lines.extend(_render_gfm_table(t_rows))

    _flush()
    if not sections:
        sections.append(
            {
                "unit_id": "docx:sec_01",
                "sec_id": "SEC-01",
                "level": 1,
                "title": "Empty Document",
                "locator": "docx:sec_01",
                "flags": [],
                "header_line": "## [UNIT:docx:sec_01] Empty Document",
                "content_lines": [""],
            }
        )

    toc = [
        {
            "sec_id": s["sec_id"],
            "level": s["level"],
            "title": s["title"],
            "unit_ids": [s["unit_id"]],
        }
        for s in sections
    ]
    return {
        "file_type": "docx",
        "total_physical_units": len(sections),
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": toc,
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": [],
        "units": sections,
    }


def _parse_text_or_md_units(path: Path, ftype: str) -> dict[str, Any]:
    raw = sanitize_text(path.read_text(encoding="utf-8", errors="replace"))
    lines = raw.split("\n")
    sections: list[dict[str, Any]] = []
    cur_title = "Preamble"
    cur_level = 1
    cur_lines: list[str] = []

    def _flush() -> None:
        nonlocal cur_lines
        if not cur_lines and sections:
            return
        idx = len(sections) + 1
        uid = f"{ftype}:sec_{idx:02d}"
        has_tbl = any("|" in ln for ln in cur_lines)
        sections.append(
            {
                "unit_id": uid,
                "sec_id": f"SEC-{idx:02d}",
                "level": cur_level,
                "title": cur_title,
                "locator": uid,
                "flags": ["TABLE"] if has_tbl else [],
                "header_line": f"## [UNIT:{uid}] {cur_title}",
                "content_lines": cur_lines if cur_lines else [""],
            }
        )
        cur_lines = []

    for ln in lines:
        mm = MD_HEADING_RE.match(ln)
        dm = DECIMAL_HEADING_RE.match(ln) if not mm else None
        if mm:
            if cur_lines:
                _flush()
            cur_level = len(mm.group(1))
            cur_title = mm.group(2).strip()
            cur_lines = [ln]
        elif dm and any(ch.isalpha() for ch in dm.group(2)):
            if cur_lines:
                _flush()
            cur_level = dm.group(1).count(".") + 1
            cur_title = f"{dm.group(1)} {dm.group(2).strip()}"
            cur_lines = [ln]
        else:
            cur_lines.append(ln)
            if len(cur_lines) >= 150 and cur_title == "Preamble":
                _flush()
                cur_title = f"Text Block {len(sections) + 1}"

    _flush()
    toc = [
        {"sec_id": s["sec_id"], "level": s["level"], "title": s["title"], "unit_ids": [s["unit_id"]]}
        for s in sections
    ]
    return {
        "file_type": ftype,
        "total_physical_units": len(sections),
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": toc,
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": [],
        "units": sections,
    }


def _parse_eml_units(path: Path) -> dict[str, Any]:
    msg = email.message_from_bytes(path.read_bytes(), policy=policy.default)
    hdr_lines = [
        f"From: {sanitize_text(str(msg.get('From', '')))}",
        f"To: {sanitize_text(str(msg.get('To', '')))}",
        f"Cc: {sanitize_text(str(msg.get('Cc', '')))}",
        f"Date: {sanitize_text(str(msg.get('Date', '')))}",
        f"Subject: {sanitize_text(str(msg.get('Subject', '')))}",
    ]
    body_parts: list[str] = []
    attachments: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            cdisp = str(part.get_content_disposition() or "")
            ctype = part.get_content_type()
            if cdisp == "attachment" or part.get_filename():
                attachments.append(sanitize_text(str(part.get_filename() or "unnamed_attachment")))
            elif ctype == "text/plain":
                try:
                    body_parts.append(sanitize_text(part.get_content()))
                except Exception:
                    payload = part.get_payload(decode=True) or b""
                    body_parts.append(sanitize_text(payload.decode("utf-8", errors="replace")))
    else:
        try:
            body_parts.append(sanitize_text(msg.get_content()))
        except Exception:
            payload = msg.get_payload(decode=True) or b""
            body_parts.append(sanitize_text(payload.decode("utf-8", errors="replace")))

    if attachments:
        hdr_lines.append("Attachments: " + ", ".join(attachments))

    units = [
        {
            "unit_id": "eml:headers",
            "sec_id": "SEC-01",
            "level": 1,
            "title": "Email Headers",
            "locator": "eml:headers",
            "flags": ["EMAIL_HEADERS"],
            "header_line": "## [UNIT:eml:headers] Email Headers",
            "content_lines": hdr_lines,
        },
        {
            "unit_id": "eml:body_01",
            "sec_id": "SEC-02",
            "level": 1,
            "title": "Email Body",
            "locator": "eml:body_01",
            "flags": [],
            "header_line": "## [UNIT:eml:body_01] Email Body",
            "content_lines": "\n\n".join(body_parts).split("\n") if body_parts else [""],
        },
    ]
    return {
        "file_type": "eml",
        "total_physical_units": len(units),
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": [
            {"sec_id": "SEC-01", "level": 1, "title": "Email Headers", "unit_ids": ["eml:headers"]},
            {"sec_id": "SEC-02", "level": 1, "title": "Email Body", "unit_ids": ["eml:body_01"]},
        ],
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": [],
        "units": units,
    }


def _parse_image_units(path: Path) -> dict[str, Any]:
    with Image.open(path) as im:
        width, height = im.size
        fmt = str(im.format or path.suffix.lstrip(".").upper())
        mode = str(im.mode)

    uid = "image:frame_1"
    units = [
        {
            "unit_id": uid,
            "sec_id": "SEC-01",
            "level": 1,
            "title": f"Image {path.name} ({width}x{height} {fmt})",
            "locator": f"{width}x{height}",
            "width": width,
            "height": height,
            "format": fmt,
            "mode": mode,
            "flags": ["PENDING_VISION"],
            "header_line": f"## [UNIT:{uid}] Image {path.name} [{width}x{height} {fmt}] [PENDING_VISION]",
            "content_lines": [
                f"<!-- IMAGE_METADATA width={width} height={height} format={fmt} mode={mode} status=PENDING_VISION -->"
            ],
        }
    ]
    return {
        "file_type": "image",
        "total_physical_units": 1,
        "image_metadata": {"width": width, "height": height, "format": fmt, "mode": mode},
        "offset_map": {"dominant_delta_offset": 0, "physical_to_logical": {}, "logical_to_physical": {}},
        "toc_hierarchy": [{"sec_id": "SEC-01", "level": 1, "title": units[0]["title"], "unit_ids": [uid]}],
        "ghost_pages": [],
        "ocr_required_pages": [],
        "sheets_metadata": [],
        "pending_vision": True,
        "units": units,
    }


def _build_two_pass_clean_markdown(
    src_id: str,
    file_path: Path,
    sha256_hex: str,
    parsed: dict[str, Any],
) -> tuple[str, str, list[dict[str, Any]]]:
    """Assemble Two-Pass Navigation Map + clean body with exact 1-based Lstart-Lend pointers."""
    units = parsed["units"]

    body_lines: list[str] = []
    rel_spans: list[tuple[int, int, int]] = []
    for u in units:
        u_start = len(body_lines)
        body_lines.append(u["header_line"])
        body_lines.extend(u["content_lines"])
        body_lines.append(f"<!-- UNIT_END:{u['unit_id']} -->")
        u_end = len(body_lines) - 1
        char_len = len(u["header_line"]) + sum(len(x) for x in u["content_lines"])
        est_tok = max(1, round(char_len / 4))
        rel_spans.append((u_start, u_end, est_tok))

    nav_line_count = 8 + len(units)

    nav_rows: list[str] = []
    finalized_units: list[dict[str, Any]] = []
    for u, (r_start, r_end, est_tok) in zip(units, rel_spans):
        l_start = nav_line_count + r_start + 1
        l_end = nav_line_count + r_end + 1
        flags_str = ",".join(u.get("flags", [])) or "OK"
        nav_rows.append(
            f"| `{u['unit_id']}` | {_escape_gfm_cell(u['title'])} | `{u['locator']}` | `L{l_start}-L{l_end}` | ~{est_tok} | `{flags_str}` |"
        )
        u_meta = {k: v for k, v in u.items() if k != "content_lines"}
        u_meta["line_start"] = l_start
        u_meta["line_end"] = l_end
        u_meta["token_estimate"] = est_tok
        finalized_units.append(u_meta)

    nav_lines = [
        "<!-- NAV_MAP_START -->",
        f"# Navigation Map - {src_id} (`{file_path.name}`)",
        (
            f"- SHA-256: `{sha256_hex}` | Type: `{parsed['file_type']}` | "
            f"Units: `{len(units)}` | Ghost Pages: `{parsed['ghost_pages']}` | "
            f"OCR/Vision Pages: `{parsed['ocr_required_pages']}`"
        ),
        "",
        "| Unit ID | Title | Locator | Lines | ~Tokens | Flags |",
        "| --- | --- | --- | --- | --- | --- |",
        *nav_rows,
        "<!-- NAV_MAP_END -->",
        "",
    ]
    assert len(nav_lines) == nav_line_count, f"Nav line count drift: {len(nav_lines)} != {nav_line_count}"

    all_lines = nav_lines + body_lines
    for u_meta in finalized_units:
        actual = all_lines[u_meta["line_start"] - 1]
        if actual != u_meta["header_line"]:
            raise RuntimeError(
                f"Two-Pass Nav pointer mismatch for {u_meta['unit_id']}: L{u_meta['line_start']}={actual!r}"
            )

    clean_md = "\n".join(all_lines) + "\n"
    nav_md = "\n".join(nav_lines[:-1]) + "\n"
    return clean_md, nav_md, finalized_units


def process_intake(
    file_path: str | Path,
    *,
    src_id: str = "SRC-001",
    intake_dir: str | Path = "/mnt/data/intake",
    chunk_rows: int = 200,
    force_sidecar: bool = False,
) -> dict[str, Any]:
    """Parse an uploaded artifact non-destructively into `<src_id>_inventory.json` & `<src_id>_clean.md`."""
    src_p = Path(file_path).resolve()
    if not src_p.is_file():
        raise FileNotFoundError(f"Source file not found: {src_p}")

    out_dir = Path(intake_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    inv_path = (out_dir / f"{src_id}_inventory.json").resolve()
    clean_path = (out_dir / f"{src_id}_clean.md").resolve()
    nav_path = (out_dir / f"{src_id}_nav.md").resolve()

    for target in (inv_path, clean_path, nav_path):
        if target == src_p:
            raise ValueError(f"Refusing to overwrite original file: {src_p}")

    orig_sha = sha256_file(src_p)
    size_bytes = src_p.stat().st_size
    ext = src_p.suffix.lower()

    if ext == ".pdf":
        parsed = _parse_pdf_units(src_p)
    elif ext == ".xlsx":
        parsed = _parse_xlsx_units(src_p, chunk_rows=chunk_rows)
    elif ext == ".csv":
        parsed = _parse_csv_units(src_p, chunk_rows=chunk_rows)
    elif ext == ".docx":
        parsed = _parse_docx_units(src_p)
    elif ext in {".md", ".txt"}:
        parsed = _parse_text_or_md_units(src_p, ext.lstrip("."))
    elif ext == ".eml":
        parsed = _parse_eml_units(src_p)
    elif ext in IMAGE_EXTENSIONS:
        parsed = _parse_image_units(src_p)
    else:
        parsed = _parse_text_or_md_units(src_p, "txt")

    clean_md, nav_md, finalized_units = _build_two_pass_clean_markdown(src_id, src_p, orig_sha, parsed)
    clean_path.write_text(clean_md, encoding="utf-8")

    needs_sidecar = (
        force_sidecar
        or size_bytes > SIDECAR_BYTE_THRESHOLD
        or (parsed["file_type"] == "pdf" and parsed["total_physical_units"] > SIDECAR_PAGE_THRESHOLD)
    )
    sidecar_str: str | None = None
    if needs_sidecar:
        nav_path.write_text(nav_md, encoding="utf-8")
        sidecar_str = str(nav_path)

    required_ids = [u["unit_id"] for u in finalized_units]
    pending_vision = bool(parsed.get("pending_vision", False))

    inventory: dict[str, Any] = {
        "schema_version": "1.1.0",
        "author": AUTHOR,
        "license": LICENSE,
        "src_id": src_id,
        "doc_id": orig_sha,
        "sha256": orig_sha,
        "filename": src_p.name,
        "source_path": str(src_p),
        "source_size_bytes": size_bytes,
        "file_type": parsed["file_type"],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "clean_md_path": str(clean_path),
        "nav_sidecar_path": sidecar_str,
        "total_physical_units": parsed["total_physical_units"],
        "offset_map": parsed["offset_map"],
        "toc_hierarchy": parsed["toc_hierarchy"],
        "sheets_metadata": parsed.get("sheets_metadata", []),
        "image_metadata": parsed.get("image_metadata"),
        "ghost_pages": parsed["ghost_pages"],
        "ghost_pages_acknowledged": [],
        "ocr_required_pages": parsed["ocr_required_pages"],
        "ocr_resolved_pages": [],
        "pending_vision": pending_vision,
        "vision_resolved_ev_ids": [],
        "status": "PENDING_VISION" if pending_vision else "INTAKE_READY_PENDING_READ",
        "required_unit_ids": required_ids,
        "consumed_unit_ids": [],
        "consumed_line_spans": {},
        "scan_coverage": 0.0 if required_ids else 1.0,
        "units": finalized_units,
    }
    inv_path.write_text(json.dumps(inventory, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    if sha256_file(src_p) != orig_sha:
        raise RuntimeError(f"Source file integrity violation detected on {src_p}")

    return {
        "src_id": src_id,
        "inventory_path": str(inv_path),
        "clean_md_path": str(clean_path),
        "nav_sidecar_path": sidecar_str,
        "file_type": inventory["file_type"],
        "status": inventory["status"],
        "total_physical_units": inventory["total_physical_units"],
        "required_unit_count": len(required_ids),
        "ghost_pages": inventory["ghost_pages"],
        "ocr_required_pages": inventory["ocr_required_pages"],
        "scan_coverage": inventory["scan_coverage"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Universal 100% File Intake, TOC & Two-Pass Navigation Map Builder")
    ap.add_argument("--file", required=True, help="Path to uploaded source artifact")
    ap.add_argument("--src-id", default="SRC-001", help="Source identifier (e.g. SRC-001)")
    ap.add_argument("--intake-dir", default="/mnt/data/intake", help="Output directory for inventory & clean Markdown")
    ap.add_argument("--chunk-rows", type=int, default=200, help="Row chunk size for XLSX/CSV tables")
    ap.add_argument("--force-sidecar", action="store_true", help="Always emit <src_id>_nav.md sidecar")
    args = ap.parse_args()

    res = process_intake(
        args.file,
        src_id=args.src_id,
        intake_dir=args.intake_dir,
        chunk_rows=args.chunk_rows,
        force_sidecar=args.force_sidecar,
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

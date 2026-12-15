#!/usr/bin/env python3
"""Deterministic Fidelity & 100% Coverage Proof Verifier for `8d-case-core`.

Mathematically verifies every `<src_id>_inventory.json` and `<src_id>_clean.md` against the raw source:
1. 100% Numeric & Sign Invariance (`numeric_invariants_ok`): multiset equality of all numbers,
   tolerances, percentages, and negative values between the raw source file and `<src_id>_clean.md`.
2. Navigation Map Line-Pointer Verification (`nav_pointers_ok`): verifies every `Lstart-Lend`
   pointer in both `<src_id>_inventory.json` and `<!-- NAV_MAP_START -->...<!-- NAV_MAP_END -->`
   resolves to the exact unit heading line in `<src_id>_clean.md`.
3. Set Reconciliation (`coverage_complete`): `set(required_unit_ids) - set(consumed_unit_ids) == set()`,
   `scan_coverage == 1.0`, zero unaddressed `ghost_pages`, zero unresolved `ocr_required_pages`,
   `not pending_vision`, and zero NUL bytes.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import email
import io
import json
import re
import sys
from collections import Counter
from email import policy
from pathlib import Path
from typing import Any

import docx
import openpyxl
from pypdf import PdfReader

AUTHOR = "David Oertel"
LICENSE = "MIT"
__author__ = AUTHOR
__license__ = LICENSE

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from intake_toc_and_context import (  # noqa: E402
    IMAGE_EXTENSIONS,
    extract_numeric_tokens,
    format_xlsx_cell,
    sanitize_text,
)

NAV_ROW_RE = re.compile(
    r"^\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*`([^`]+)`\s*\|\s*`L(\d+)-L(\d+)`\s*\|\s*~(\d+)\s*\|\s*`([^`]+)`\s*\|$"
)


def _extract_raw_source_tokens(source_path: Path, file_type: str) -> Counter[str]:
    ext = source_path.suffix.lower()
    if file_type == "image" or ext in IMAGE_EXTENSIONS:
        return Counter()

    chunks: list[str] = []
    if file_type == "pdf" or ext == ".pdf":
        reader = PdfReader(str(source_path))
        for page in reader.pages:
            chunks.append(sanitize_text(page.extract_text() or ""))
    elif file_type == "xlsx" or ext == ".xlsx":
        wb_f = openpyxl.load_workbook(source_path, keep_vba=False, data_only=False)
        wb_v = openpyxl.load_workbook(source_path, keep_vba=False, data_only=True)
        try:
            for sname in wb_f.sheetnames:
                ws_f, ws_v = wb_f[sname], wb_v[sname]
                max_r = max(ws_f.max_row or 1, 1)
                max_c = max(ws_f.max_column or 1, 1)
                for r in range(1, max_r + 1):
                    for c in range(1, max_c + 1):
                        val = format_xlsx_cell(ws_f.cell(r, c).value, ws_v.cell(r, c).value)
                        if val:
                            chunks.append(val)
        finally:
            wb_f.close()
            wb_v.close()
    elif file_type == "csv" or ext == ".csv":
        raw = sanitize_text(source_path.read_text(encoding="utf-8", errors="replace"))
        sample = raw[:4096]
        try:
            delim = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
        except Exception:
            delim = ";" if sample.count(";") > sample.count(",") else ","
        for row in csv.reader(io.StringIO(raw), delimiter=delim):
            for c in row:
                if c:
                    chunks.append(sanitize_text(c))
    elif file_type == "docx" or ext == ".docx":
        document = docx.Document(str(source_path))
        for block in document.iter_inner_content():
            if hasattr(block, "style") and hasattr(block, "text"):
                t = sanitize_text(block.text).strip()
                if t:
                    chunks.append(t)
            elif hasattr(block, "rows"):
                for row in block.rows:
                    for cell in row.cells:
                        t = sanitize_text(cell.text).replace("\n", " ").strip()
                        if t:
                            chunks.append(t)
    elif file_type == "eml" or ext == ".eml":
        msg = email.message_from_bytes(source_path.read_bytes(), policy=policy.default)
        for h in ("From", "To", "Cc", "Date", "Subject"):
            chunks.append(f"{h}: {sanitize_text(str(msg.get(h, '')))}")
        atts: list[str] = []
        if msg.is_multipart():
            for part in msg.walk():
                cdisp = str(part.get_content_disposition() or "")
                if cdisp == "attachment" or part.get_filename():
                    atts.append(sanitize_text(str(part.get_filename() or "unnamed_attachment")))
                elif part.get_content_type() == "text/plain":
                    try:
                        chunks.append(sanitize_text(part.get_content()))
                    except Exception:
                        payload = part.get_payload(decode=True) or b""
                        chunks.append(sanitize_text(payload.decode("utf-8", errors="replace")))
        else:
            try:
                chunks.append(sanitize_text(msg.get_content()))
            except Exception:
                payload = msg.get_payload(decode=True) or b""
                chunks.append(sanitize_text(payload.decode("utf-8", errors="replace")))
        if atts:
            chunks.append("Attachments: " + ", ".join(atts))
    else:
        chunks.append(sanitize_text(source_path.read_text(encoding="utf-8", errors="replace")))

    counter: Counter[str] = Counter()
    for ch in chunks:
        counter.update(extract_numeric_tokens(ch))
    return counter


def _extract_clean_md_content_tokens(clean_lines: list[str]) -> Counter[str]:
    """Extract numeric tokens strictly from body content lines (excluding Nav-Map and unit wrappers)."""
    counter: Counter[str] = Counter()
    in_nav = False
    for ln in clean_lines:
        s = ln.strip()
        if s == "<!-- NAV_MAP_START -->":
            in_nav = True
            continue
        if s == "<!-- NAV_MAP_END -->":
            in_nav = False
            continue
        if in_nav:
            continue
        if ln.startswith("## [UNIT:") or (s.startswith("<!--") and s.endswith("-->")):
            continue
        counter.update(extract_numeric_tokens(ln))
    return counter


def verify_intake_fidelity(inventory_path: str | Path) -> dict[str, Any]:
    """Run full mathematical fidelity, Nav-Map pointer, and 100% set-reconciliation audit."""
    inv_p = Path(inventory_path)
    if not inv_p.is_file():
        raise FileNotFoundError(f"Inventory JSON not found: {inv_p}")

    inv = json.loads(inv_p.read_text(encoding="utf-8"))
    src_p = Path(inv["source_path"])
    clean_p = Path(inv["clean_md_path"])
    if not clean_p.is_file():
        alt = inv_p.parent / clean_p.name
        if alt.is_file():
            clean_p = alt

    if not src_p.is_file():
        raise FileNotFoundError(f"Raw source file missing during fidelity check: {src_p}")
    if not clean_p.is_file():
        raise FileNotFoundError(f"Clean Markdown file missing during fidelity check: {clean_p}")

    clean_bytes = clean_p.read_bytes()
    nul_bytes_ok = b"\x00" not in clean_bytes
    clean_lines = clean_bytes.decode("utf-8").splitlines()

    raw_counter = _extract_raw_source_tokens(src_p, inv["file_type"])
    clean_counter = _extract_clean_md_content_tokens(clean_lines)
    missing_nums = dict(raw_counter - clean_counter)
    spurious_nums = dict(clean_counter - raw_counter)
    numeric_invariants_ok = len(missing_nums) == 0 and len(spurious_nums) == 0

    pointer_errors: list[str] = []
    units = inv.get("units", [])
    units_by_id = {u["unit_id"]: u for u in units}

    for u in units:
        uid = u["unit_id"]
        ls = int(u.get("line_start", 0))
        le = int(u.get("line_end", 0))
        if not (1 <= ls <= le <= len(clean_lines)):
            pointer_errors.append(f"{uid}: out-of-bounds L{ls}-L{le} (total_lines={len(clean_lines)})")
            continue
        actual_hdr = clean_lines[ls - 1]
        if not actual_hdr.startswith(f"## [UNIT:{uid}]"):
            pointer_errors.append(f"{uid}: L{ls} does not point to unit heading (got {actual_hdr!r})")
        actual_end = clean_lines[le - 1].strip()
        if actual_end != f"<!-- UNIT_END:{uid} -->":
            pointer_errors.append(f"{uid}: L{le} does not point to unit end marker (got {actual_end!r})")

    in_nav = False
    nav_rows_checked = 0
    for ln in clean_lines:
        s = ln.strip()
        if s == "<!-- NAV_MAP_START -->":
            in_nav = True
            continue
        if s == "<!-- NAV_MAP_END -->":
            in_nav = False
            break
        if in_nav and s.startswith("| `"):
            m = NAV_ROW_RE.match(s)
            if not m:
                pointer_errors.append(f"Malformed Nav-Map row: {s}")
                continue
            uid, _, _, ls_str, le_str, _, _ = m.groups()
            nav_rows_checked += 1
            ls, le = int(ls_str), int(le_str)
            if uid not in units_by_id:
                pointer_errors.append(f"Nav-Map references unknown unit_id {uid}")
                continue
            u = units_by_id[uid]
            if ls != int(u["line_start"]) or le != int(u["line_end"]):
                pointer_errors.append(
                    f"Nav-Map L{ls}-L{le} mismatches inventory L{u['line_start']}-L{u['line_end']} for {uid}"
                )
            elif not (1 <= ls <= le <= len(clean_lines)) or not clean_lines[ls - 1].startswith(f"## [UNIT:{uid}]"):
                pointer_errors.append(f"Nav-Map L{ls} does not resolve to heading for {uid}")

    if nav_rows_checked != len(units):
        pointer_errors.append(f"Nav-Map row count ({nav_rows_checked}) != unit count ({len(units)})")

    nav_pointers_ok = len(pointer_errors) == 0

    required_set = set(inv.get("required_unit_ids", []))
    consumed_set = set(inv.get("consumed_unit_ids", []))
    unconsumed = sorted(required_set - consumed_set)
    computed_cov = round(len(required_set & consumed_set) / len(required_set), 6) if required_set else 1.0

    ack_ghosts = set(int(p) for p in inv.get("ghost_pages_acknowledged", []))
    unaddressed_ghost_pages = [
        int(p)
        for p in inv.get("ghost_pages", [])
        if int(p) not in ack_ghosts and f"pdf:page_{p}" not in consumed_set
    ]

    resolved_ocr = set(int(p) for p in inv.get("ocr_resolved_pages", []))
    unresolved_ocr_pages = [int(p) for p in inv.get("ocr_required_pages", []) if int(p) not in resolved_ocr]
    pending_vision = bool(inv.get("pending_vision", False))

    intake_integrity_ok = bool(numeric_invariants_ok and nav_pointers_ok and nul_bytes_ok)
    coverage_complete = bool(
        intake_integrity_ok
        and len(unconsumed) == 0
        and computed_cov == 1.0
        and len(unaddressed_ghost_pages) == 0
        and len(unresolved_ocr_pages) == 0
        and not pending_vision
    )

    return {
        "src_id": inv.get("src_id"),
        "filename": inv.get("filename"),
        "file_type": inv.get("file_type"),
        "nul_bytes_ok": nul_bytes_ok,
        "numeric_invariants_ok": numeric_invariants_ok,
        "raw_numeric_token_count": sum(raw_counter.values()),
        "clean_numeric_token_count": sum(clean_counter.values()),
        "missing_numbers": missing_nums,
        "spurious_numbers": spurious_nums,
        "nav_pointers_ok": nav_pointers_ok,
        "nav_rows_checked": nav_rows_checked,
        "pointer_errors": pointer_errors,
        "intake_integrity_ok": intake_integrity_ok,
        "scan_coverage": computed_cov,
        "unconsumed_unit_ids": unconsumed,
        "unaddressed_ghost_pages": unaddressed_ghost_pages,
        "unresolved_ocr_pages": unresolved_ocr_pages,
        "pending_vision": pending_vision,
        "coverage_complete": coverage_complete,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic Fidelity & 100% Coverage Proof Verifier")
    ap.add_argument("--inventory", help="Path to <src_id>_inventory.json")
    ap.add_argument("--src-id", default="SRC-001", help="Source ID if --inventory omitted")
    ap.add_argument("--intake-dir", default="/mnt/data/intake", help="Intake directory if --inventory omitted")
    ap.add_argument("--require-complete", action="store_true", help="Exit non-zero if coverage_complete is False")
    args = ap.parse_args()

    inv_path = Path(args.inventory) if args.inventory else (Path(args.intake_dir) / f"{args.src_id}_inventory.json")
    res = verify_intake_fidelity(inv_path)
    print(json.dumps(res, indent=2, ensure_ascii=True))
    if not res["intake_integrity_ok"]:
        return 1
    if args.require_complete and not res["coverage_complete"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

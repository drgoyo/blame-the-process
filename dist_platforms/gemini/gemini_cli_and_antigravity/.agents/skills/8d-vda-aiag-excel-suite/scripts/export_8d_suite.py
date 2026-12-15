#!/usr/bin/env python3
"""Clean-room English VDA / AIAG Automotive 8D Excel Suite Exporter.

Features:
- Strictly enforces English-only standard VDA/AIAG exports ('en' only; ValueError otherwise).
- Full 2-sheet 8D architecture (VDA_AIAG_8D_Report_Template_EN.xlsx):
  1. Sheet 1 ('8D Report'): structured text & data only + automatic '[see Attachment A1: ...]' cross-references.
  2. Sheet 2 ('Attachments'): direct Excel header formulas linked to '8D Report' (0 #NAME?), numbered blocks
     A1..An with SRC/EV/Calc provenance + SHA-256, and proportional non-overlapping PNG/JPG image embedding.
- Merged-cell safe writing, No-Same-Filename-Overwrite guard, and mandatory verify_xlsx() OOXML check.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from copy import copy
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from PIL import Image as PILImage

AUTHOR = "David Oertel"
LICENSE = "MIT"
SUPPORTED_EXPORT_LANGUAGES = frozenset({"en"})

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _resolve_registry_path() -> Path:
    candidates = [
        SKILL_ROOT / "references" / "template_registry.json",
        SKILL_ROOT.parent.parent / "references" / "template_registry.json",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError("Cannot locate references/template_registry.json")


def _resolve_template_file(rel_path: str, registry_path: Path) -> Path:
    candidates = [
        registry_path.parent.parent / rel_path,
        SKILL_ROOT / rel_path,
        SKILL_ROOT.parent.parent / rel_path,
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError(f"Template file not found: {rel_path}")


def _standalone_verify_xlsx(path: str | Path) -> dict[str, Any]:
    """Self-contained OOXML ZIP, XML, and formula-error verification."""
    p = Path(path)
    if not p.is_file():
        return {"status": "PACKAGE_CHECK_FAILED", "error": "file_missing"}
    try:
        with zipfile.ZipFile(p, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                return {"status": "PACKAGE_CHECK_FAILED", "error": f"bad_crc:{bad}"}
            names = set(zf.namelist())
            if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                return {"status": "PACKAGE_CHECK_FAILED", "error": "missing_ooxml_parts"}
            for name in names:
                if name.endswith((".xml", ".rels")):
                    ET.fromstring(zf.read(name))
        wb = openpyxl.load_workbook(p, keep_vba=False, data_only=False)
        formula_errors: list[str] = []
        for sname in wb.sheetnames:
            ws = wb[sname]
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and any(
                        err in cell.value for err in ("#NAME?", "#REF!", "#VALUE!", "#DIV/0!", "#N/A")
                    ):
                        formula_errors.append(f"{sname}!{cell.coordinate}:{cell.value}")
        sheets = wb.sheetnames
        wb.close()
        if formula_errors:
            return {"status": "PACKAGE_CHECK_FAILED", "error": "formula_errors", "details": formula_errors}
        return {"status": "PACKAGE_CHECK_PASSED", "sheets": sheets, "verifier": "standalone_ooxml"}
    except Exception as exc:
        return {"status": "PACKAGE_CHECK_FAILED", "error": str(exc)}


verify_xlsx = _standalone_verify_xlsx


def _validate_export_lang(lang: str) -> str:
    ltag = str(lang).strip().lower()
    if ltag not in SUPPORTED_EXPORT_LANGUAGES:
        raise ValueError(
            f"Unsupported template export language {lang!r}. "
            "Public VDA/AIAG templates strictly support clean Engineering English ('en') only."
        )
    return ltag


def load_registry() -> tuple[dict[str, Any], Path]:
    reg_path = _resolve_registry_path()
    return json.loads(reg_path.read_text(encoding="utf-8")), reg_path


def _ensure_no_overwrite(src: Path, dst: Path) -> None:
    if src.resolve() == dst.resolve():
        raise ValueError(f"Output path must not overwrite source template: {dst}")


def _safe_write_cell(ws: openpyxl.worksheet.worksheet.Worksheet, coord: str, value: Any) -> None:
    if value is None:
        return
    for rng in ws.merged_cells.ranges:
        if coord in rng:
            ws.cell(rng.min_row, rng.min_col).value = value
            return
    ws[coord].value = value


def _embed_proportional_image(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    anchor_coord: str,
    image_path: Path | str,
    max_width_px: int = 620,
    max_height_px: int = 300,
) -> None:
    img_p = Path(image_path)
    if not img_p.is_file():
        raise FileNotFoundError(f"Attachment image not found: {img_p}")
    with PILImage.open(img_p) as pil_img:
        w, h = pil_img.size
    if w <= 0 or h <= 0:
        raise ValueError(f"Invalid image dimensions for {img_p}")
    scale = min(max_width_px / w, max_height_px / h, 1.0)
    xl_img = XLImage(str(img_p))
    xl_img.width = max(1, int(w * scale))
    xl_img.height = max(1, int(h * scale))
    ws.add_image(xl_img, anchor_coord)


def _prepare_attachment_block(
    ws2: openpyxl.worksheet.worksheet.Worksheet,
    block_idx: int,
    layout: dict[str, Any],
) -> dict[str, Any]:
    """Ensure attachment block block_idx exists cleanly with header, meta row, caption, and merged anchor."""
    stride = int(layout["block_stride_rows"])
    offset = block_idx * stride
    hdr_row = int(layout["first_header_row"]) + offset
    meta_row = int(layout["first_meta_row"]) + offset
    cap_row = int(layout["first_caption_row"]) + offset
    anc_start = int(layout["first_anchor_start_row"]) + offset
    anc_span = int(layout["anchor_row_span"])
    anc_end = anc_start + anc_span - 1

    if block_idx > 0:
        thin = Side(border_style="thin", color="A0AAB2")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        fill_bar = PatternFill("solid", fgColor="59788E")
        fill_input = PatternFill("solid", fgColor="F9FAFB")
        fill_label = PatternFill("solid", fgColor="F4F6F8")
        fill_anchor = PatternFill("solid", fgColor="FFFFFF")
        font_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        font_text = Font(name="Calibri", size=10, color="1F2937")
        font_muted = Font(name="Calibri", size=9, italic=True, color="4B5563")

        ws2.cell(hdr_row, 2, "Attachment ID")
        ws2.cell(hdr_row, 3, "Discipline")
        ws2.merge_cells(f"D{hdr_row}:E{hdr_row}")
        ws2.cell(hdr_row, 4, "Description")
        ws2.cell(hdr_row, 6, "Source / Evidence / Calc Ref")
        ws2.merge_cells(f"G{hdr_row}:H{hdr_row}")
        ws2.cell(hdr_row, 7, "SHA-256 Digest")
        for c in range(2, 9):
            cell = ws2.cell(hdr_row, c)
            cell.fill = fill_bar
            cell.font = font_hdr
            cell.border = border
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws2.row_dimensions[hdr_row].height = 20

        ws2.merge_cells(f"D{meta_row}:E{meta_row}")
        ws2.merge_cells(f"G{meta_row}:H{meta_row}")
        for c in range(2, 9):
            cell = ws2.cell(meta_row, c)
            cell.fill = fill_input
            cell.font = font_text
            cell.border = border
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws2.row_dimensions[meta_row].height = 30

        ws2.merge_cells(f"B{cap_row}:H{cap_row}")
        ws2.cell(cap_row, 2, "Visual Evidence / Chart Anchor Zone (Proportional Image Embed)")
        ws2.cell(cap_row, 2).font = font_muted
        for c in range(2, 9):
            ws2.cell(cap_row, c).fill = fill_label
            ws2.cell(cap_row, c).border = border
        ws2.row_dimensions[cap_row].height = 18

        ws2.merge_cells(f"B{anc_start}:H{anc_end}")
        for r in range(anc_start, anc_end + 1):
            ws2.row_dimensions[r].height = 18
            for c in range(2, 9):
                ws2.cell(r, c).fill = fill_anchor
                ws2.cell(r, c).border = border

    return {
        "att_id_cell": f"B{meta_row}",
        "discipline_cell": f"C{meta_row}",
        "desc_cell": f"D{meta_row}",
        "source_cell": f"F{meta_row}",
        "sha_cell": f"G{meta_row}",
        "anchor_cell": f"B{anc_start}",
    }


def export_report(
    template_key: str,
    data: dict[str, Any],
    output_path: Path | str,
    *,
    lang: str = "en",
    attachments: list[dict[str, Any]] | None = None,
    ok_image_path: Path | str | None = None,
    nok_image_path: Path | str | None = None,
) -> dict[str, Any]:
    """Export case data into a VDA/AIAG standard Excel template with OOXML verification."""
    _validate_export_lang(lang)
    registry, reg_path = load_registry()
    templates = registry["templates"]
    if template_key not in templates:
        raise KeyError(f"Unknown template_key {template_key!r}. Valid keys: {list(templates)}")

    spec = templates[template_key]
    src_path = _resolve_template_file(spec["relative_path"], reg_path)
    dst_path = Path(output_path)
    _ensure_no_overwrite(src_path, dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.load_workbook(src_path, keep_vba=False)
    ws = wb[spec["primary_sheet"]]
    fields = spec["fields"]

    if template_key == "8d_en":
        for key, coord in fields.items():
            if key in data:
                _safe_write_cell(ws, coord, data[key])

        if attachments:
            ws2 = wb[spec["attachments_sheet"]]
            layout = spec["attachment_layout"]
            cross_refs_by_field: dict[str, list[str]] = {}
            for idx, att in enumerate(attachments):
                cells = _prepare_attachment_block(ws2, idx, layout)
                att_id = str(att.get("attachment_id", f"A{idx + 1}"))
                discipline = str(att.get("discipline", "D4"))
                desc = str(att.get("description", ""))
                source_ref = str(att.get("source_ref", ""))
                sha = str(att.get("sha256", ""))
                _safe_write_cell(ws2, cells["att_id_cell"], att_id)
                _safe_write_cell(ws2, cells["discipline_cell"], discipline)
                _safe_write_cell(ws2, cells["desc_cell"], desc)
                _safe_write_cell(ws2, cells["source_cell"], source_ref)
                _safe_write_cell(ws2, cells["sha_cell"], sha)

                img_path = att.get("image_path")
                if img_path:
                    _embed_proportional_image(ws2, cells["anchor_cell"], img_path)

                target_field = att.get("sheet1_field")
                if target_field and target_field in fields:
                    cross_refs_by_field.setdefault(target_field, []).append(
                        f"[see Attachment {att_id}: {desc}]"
                    )

            for f_key, notes in cross_refs_by_field.items():
                coord = fields[f_key]
                existing = str(ws[coord].value or "").strip()
                suffix = " ".join(notes)
                _safe_write_cell(ws, coord, f"{existing}\n{suffix}".strip() if existing else suffix)

    elif template_key == "5w_en":
        for key, coord in fields.items():
            if key in data:
                _safe_write_cell(ws, coord, data[key])

        # Support multi-row evidence/reverse-logic cells (rows 9..13, 18..22, 27..31)
        leg_rows = [
            ("occ", 9),
            ("det", 18),
            ("sys", 27),
        ]
        for prefix, start_r in leg_rows:
            for step_i in range(1, 6):
                r = start_r + step_i - 1
                w_val = data.get(f"{prefix}_why{step_i}")
                if w_val is not None:
                    _safe_write_cell(ws, f"C{r}", w_val)
                ev_val = data.get(f"{prefix}_ev{step_i}")
                if ev_val is not None:
                    _safe_write_cell(ws, f"F{r}", ev_val)
                rev_val = data.get(f"{prefix}_rev{step_i}")
                if rev_val is not None:
                    _safe_write_cell(ws, f"G{r}", rev_val)

    elif template_key == "ishikawa_en":
        for header_k in ("case_id", "date", "problem_title"):
            if header_k in data:
                _safe_write_cell(ws, fields[header_k], data[header_k])

        branch_map = {
            "Man": fields["man_start_row"],
            "Machine": fields["machine_start_row"],
            "Method": fields["method_start_row"],
            "Material": fields["material_start_row"],
            "Measurement": fields["measurement_start_row"],
            "Milieu": fields["milieu_start_row"],
        }
        max_rows = int(fields["max_rows_per_category"])
        ish_data = data.get("ishikawa_6m", {})
        for branch, start_r in branch_map.items():
            items = ish_data.get(branch, [])[:max_rows]
            for i, entry in enumerate(items):
                r = start_r + i
                if isinstance(entry, dict):
                    _safe_write_cell(ws, f"{fields['cause_col']}{r}", entry.get("cause", ""))
                    _safe_write_cell(ws, f"{fields['evidence_col']}{r}", entry.get("evidence_coverage", "MEDIUM"))
                    _safe_write_cell(ws, f"{fields['test_col']}{r}", entry.get("test", ""))
                    _safe_write_cell(ws, f"{fields['verified_col']}{r}", entry.get("verified", "N"))
                    _safe_write_cell(ws, f"{fields['ev_id_col']}{r}", entry.get("ev_id", ""))
                else:
                    _safe_write_cell(ws, f"{fields['cause_col']}{r}", str(entry))

    elif template_key == "qa_en":
        for key, coord in fields.items():
            if key in data and "anchor" not in key:
                _safe_write_cell(ws, coord, data[key])
        if ok_image_path:
            _safe_write_cell(ws, fields["ok_photo_anchor"], "")
            _embed_proportional_image(ws, fields["ok_photo_anchor"], ok_image_path, max_width_px=260, max_height_px=200)
        if nok_image_path:
            _safe_write_cell(ws, fields["nok_photo_anchor"], "")
            _embed_proportional_image(ws, fields["nok_photo_anchor"], nok_image_path, max_width_px=260, max_height_px=200)

    wb.save(dst_path)
    wb.close()

    check = verify_xlsx(dst_path)
    if check["status"] != "PACKAGE_CHECK_PASSED":
        raise RuntimeError(f"OOXML post-export check failed: {check}")

    return {
        "template_key": template_key,
        "output_path": str(dst_path),
        "verify_xlsx": check,
        "attachments_count": len(attachments or []),
    }

#!/usr/bin/env python3
"""Phase 2: Programmatic Generator for 5 Clean, Generic VDA/AIAG Standard Excel Templates (English Only).

Generates 5 zero-PII, zero-macro, Slate-styled `.xlsx` templates under
`dist_librechat/03_librechat_skills/references/templates/` and builds
`dist_librechat/03_librechat_skills/references/template_registry.json` deterministically:
1. `VDA_AIAG_8D_Report_Template_EN.xlsx` (2-Sheet Architecture: `8D Report` + `Attachments`)
2. `AIAG_VDA_5Why_3Legged_Template_EN.xlsx` (3-Legged 5-Why with Evidence ID & Reverse-Logic Checks)
3. `VDA_AIAG_Ishikawa_6M_Template_EN.xlsx` (6M Cause-and-Effect & Evidence Governance Matrix)
4. `VDA_AIAG_Quality_Alert_Template_EN.xlsx` (One-Page Shopfloor Quality Alert & Containment Notice)
5. `Automotive_Risk_Assessment_Template_EN.xlsx` (Generic 4-Module VDA/ISO 31000/PSCR Workbook)
"""

from __future__ import annotations

__author__ = "David Oertel"
__license__ = "MIT"

import hashlib
import json
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
REFS_DIR = WORKSPACE_ROOT / "dist_librechat" / "03_librechat_skills" / "references"
TEMPLATES_DIR = REFS_DIR / "templates"
REGISTRY_PATH = REFS_DIR / "template_registry.json"

# Automotive Engineering Slate palette
FILL_PRIMARY = PatternFill("solid", fgColor="253746")
FILL_SECONDARY = PatternFill("solid", fgColor="59788E")
FILL_LABEL = PatternFill("solid", fgColor="E9EEF2")
FILL_INPUT = PatternFill("solid", fgColor="F4F6F8")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_ANCHOR = PatternFill("solid", fgColor="F9FAFB")

FONT_HERO = Font(name="Arial", size=14, bold=True, color="FFFFFF")
FONT_SUBHERO = Font(name="Arial", size=9, italic=True, color="E9EEF2")
FONT_SECTION = Font(name="Arial", size=10, bold=True, color="FFFFFF")
FONT_LABEL = Font(name="Arial", size=10, bold=True, color="1A252F")
FONT_TEXT = Font(name="Arial", size=10, color="1A252F")
FONT_MUTED = Font(name="Arial", size=9, italic=True, color="5C6B77")

THIN_SIDE = Side(style="thin", color="A0AAB2")
MED_DARK = Side(style="medium", color="253746")
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_SECTION = Border(left=MED_DARK, right=MED_DARK, top=MED_DARK, bottom=THIN_SIDE)

ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_TOP_LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

EXCEL_ERRORS = ("#NAME?", "#REF!", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!")


def _configure_sheet_base(ws, title: str, col_widths: dict[str, float]) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width
    ws.title = title


def _style_banner(ws, max_col: int, title: str, subtitle: str) -> None:
    end_col = get_column_letter(max_col)
    ws.merge_cells(f"B1:{end_col}1")
    ws.merge_cells(f"B2:{end_col}2")
    ws["B1"].value = title
    ws["B1"].font = FONT_HERO
    ws["B1"].fill = FILL_PRIMARY
    ws["B1"].alignment = ALIGN_LEFT
    ws["B2"].value = subtitle
    ws["B2"].font = FONT_SUBHERO
    ws["B2"].fill = FILL_PRIMARY
    ws["B2"].alignment = ALIGN_LEFT
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 18
    for r in (1, 2):
        for c in range(2, max_col + 1):
            ws.cell(r, c).fill = FILL_PRIMARY


def _style_section_bar(ws, row: int, start_col: int, end_col: int, text: str) -> None:
    if end_col > start_col:
        ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    for c in range(start_col, end_col + 1):
        cell = ws.cell(row, c)
        cell.fill = FILL_SECONDARY
        cell.border = BORDER_SECTION
    top_left = ws.cell(row, start_col)
    top_left.value = text
    top_left.font = FONT_SECTION
    top_left.alignment = ALIGN_LEFT
    ws.row_dimensions[row].height = 22


def _style_kv_row(
    ws,
    row: int,
    label_col: int,
    val_start: int,
    val_end: int,
    label: str,
    *,
    height: float = 24,
    input_fill: PatternFill = FILL_INPUT,
) -> None:
    lbl = ws.cell(row, label_col)
    lbl.value = label
    lbl.font = FONT_LABEL
    lbl.fill = FILL_LABEL
    lbl.alignment = ALIGN_TOP_LEFT if height > 30 else ALIGN_LEFT
    lbl.border = BORDER_CELL
    if val_end > val_start:
        ws.merge_cells(start_row=row, start_column=val_start, end_row=row, end_column=val_end)
    for c in range(val_start, val_end + 1):
        cell = ws.cell(row, c)
        cell.fill = input_fill
        cell.border = BORDER_CELL
        cell.font = FONT_TEXT
        cell.alignment = ALIGN_TOP_LEFT if height > 30 else ALIGN_LEFT
    ws.row_dimensions[row].height = height


def _set_props(wb: openpyxl.Workbook, title: str, subject: str) -> None:
    wb.properties.creator = "David Oertel"
    wb.properties.lastModifiedBy = "David Oertel"
    wb.properties.title = title
    wb.properties.subject = subject


def build_8d_report_template(out_path: Path) -> dict[str, Any]:
    wb = openpyxl.Workbook()
    _set_props(wb, "VDA/AIAG 8D Problem-Solving Report Template (EN)", "Automotive 8D Report + Attachments")

    # Sheet 1: 8D Report
    ws1 = wb.active
    cols = {"A": 2, "B": 26, "C": 22, "D": 18, "E": 18, "F": 24, "G": 22, "H": 18}
    _configure_sheet_base(ws1, "8D Report", cols)
    _style_banner(
        ws1,
        8,
        "AUTOMOTIVE 8D PROBLEM-SOLVING REPORT (VDA Volume 8D / AIAG CQI-20 / IATF 16949)",
        "Two-Sheet Standard Template: Sheet 1 = Structured Text & Data | Sheet 2 = Evidence Attachments & Plots | Approval: PENDING_HUMAN_REVIEW",
    )

    # Header Metadata Block (rows 4-8)
    _style_kv_row(ws1, 4, 2, 3, 5, "Customer Ref. No.:")
    _style_kv_row(ws1, 4, 6, 7, 8, "Internal Ref. No.:")
    _style_kv_row(ws1, 5, 2, 3, 5, "8D Title:")
    _style_kv_row(ws1, 5, 6, 7, 8, "Part Number / Drawing Rev.:")
    _style_kv_row(ws1, 6, 2, 3, 5, "Complaint Date:")
    _style_kv_row(ws1, 6, 6, 7, 8, "Report Status / Date:")
    _style_kv_row(ws1, 7, 2, 3, 5, "Complaint Type (0-km / Field / Internal):")
    _style_kv_row(ws1, 7, 6, 7, 8, "Safety / Regulatory Relevance (Y/N):")
    _style_kv_row(ws1, 8, 2, 3, 5, "Customer / OEM Plant:")
    _style_kv_row(ws1, 8, 6, 7, 8, "Production Site / Line:")

    dv_type = DataValidation(type="list", formula1='"0-km,Field,Internal"', allow_blank=True)
    dv_safety = DataValidation(type="list", formula1='"N,Y"', allow_blank=True)
    ws1.add_data_validation(dv_type)
    ws1.add_data_validation(dv_safety)
    dv_type.add("C7")
    dv_safety.add("G7")

    # D0
    _style_section_bar(ws1, 10, 2, 8, "D0 - Emergency Response Actions (ERA), Pre-8D Triage & PSCR Assessment")
    _style_kv_row(ws1, 11, 2, 3, 8, "D0 Symptoms, ERA & Escalation Tier:", height=46)

    # D1
    _style_section_bar(ws1, 13, 2, 8, "D1 - Establish Cross-Functional Problem-Solving Team")
    _style_kv_row(ws1, 14, 2, 3, 8, "Team Champion / 8D Leader:")
    _style_kv_row(ws1, 15, 2, 3, 8, "Cross-Functional Team Members:", height=34)

    # D2
    _style_section_bar(ws1, 17, 2, 8, "D2 - Problem Description (5W2H, Kepner-Tregoe Is/Is-Not, VDA 5 MSA, NTF)")
    _style_kv_row(ws1, 18, 2, 3, 8, "Customer Problem Statement:", height=44)
    _style_kv_row(ws1, 19, 2, 3, 8, "Internal Technical Analysis (5W2H & Is/Is-Not):", height=52)
    _style_kv_row(ws1, 20, 2, 3, 8, "Defect Quantities, PPM, Suspect Lots & MSA Status:", height=34)

    # D3
    _style_section_bar(ws1, 22, 2, 8, "D3 - Interim Containment Actions (Supply-Chain Mass Balance & Clean Point)")
    _style_kv_row(ws1, 23, 2, 3, 8, "Containment Actions & Stock Balance (Plant / WH / Transit / OEM):", height=56)
    _style_kv_row(ws1, 24, 2, 3, 5, "Verified Clean Point / Marking ID:")
    _style_kv_row(ws1, 24, 6, 7, 8, "Containment Implemented Date:")

    # D4
    _style_section_bar(ws1, 26, 2, 8, "D4 - Root Cause Analysis (3-Legged 5-Why: Occurrence & Escape / Non-Detection)")
    _style_kv_row(ws1, 27, 2, 3, 8, "Occurrence Root Cause (RCO - Technical):", height=42)
    _style_kv_row(ws1, 28, 2, 3, 8, "Occurrence Root Cause (RCO - Systemic):", height=38)
    _style_kv_row(ws1, 29, 2, 3, 8, "Escape / Non-Detection Root Cause (RCE - Technical):", height=42)
    _style_kv_row(ws1, 30, 2, 3, 8, "Escape / Non-Detection Root Cause (RCE - Systemic):", height=38)
    _style_kv_row(ws1, 31, 2, 3, 8, "Switch-On/Off Physical & Statistical Verification:", height=40)

    # D5
    _style_section_bar(ws1, 33, 2, 8, "D5 - Permanent Corrective Actions (CQI-18 Poka-Yoke & VDA 2 PPA / PPAP)")
    _style_kv_row(ws1, 34, 2, 3, 8, "PCA for Occurrence (1:1 Mapped to RCO):", height=46)
    _style_kv_row(ws1, 35, 2, 3, 8, "PCA for Detection & Red-Rabbit Challenge Test (1:1 RCE):", height=46)
    _style_kv_row(ws1, 36, 2, 3, 8, "VDA 2 PPA / AIAG PPAP Trigger & Side-Effect Risk Check:", height=32)

    # D6
    _style_section_bar(ws1, 38, 2, 8, "D6 - Implementation & Quantitative Effectiveness Validation")
    _style_kv_row(ws1, 39, 2, 3, 8, "PCA Cut-In Date, Serial/Lot & Implementation Summary:", height=40)
    _style_kv_row(ws1, 40, 2, 3, 5, "Statistical Validation (c=0 Sample / Cpk):", height=44)
    _style_kv_row(ws1, 40, 6, 7, 8, "D3 Containment Exit Date:", height=44)

    # D7
    _style_section_bar(ws1, 42, 2, 8, "D7 - Systemic Prevention (PFMEA AP, Control Plan 2024 & Read-Across)")
    _style_kv_row(ws1, 43, 2, 3, 8, "PFMEA (AIAG-VDA 2019 AP H/M/L) & Control Plan 2024 Updates:", height=44)
    _style_kv_row(ws1, 44, 2, 3, 8, "Horizontal Read-Across (Similar Lines / Plants / Products):", height=38)

    # D8
    _style_section_bar(ws1, 46, 2, 8, "D8 - Formal Closure, Lessons Learned & Team Recognition")
    _style_kv_row(ws1, 47, 2, 3, 5, "Closure Summary, Lessons Learned & Recognition:", height=44)
    _style_kv_row(ws1, 47, 6, 7, 8, "Human Sign-Off / Closure Date:", height=44)

    # Sheet 2: Attachments
    ws2 = wb.create_sheet("Attachments")
    _configure_sheet_base(ws2, "Attachments", cols)
    _style_banner(
        ws2,
        8,
        "8D REPORT EVIDENCE ATTACHMENTS, PHOTOS & STATISTICAL PLOTS",
        "Header cells dynamically link to '8D Report'. Visual evidence and plots embed below without overlapping Sheet 1.",
    )

    # Direct standard Excel formulas to '8D Report' (zero #NAME? errors)
    header_formulas = {
        "C4": "=IF('8D Report'!$C$4=\"\",\"\",'8D Report'!$C$4)",
        "G4": "=IF('8D Report'!$G$4=\"\",\"\",'8D Report'!$G$4)",
        "C5": "=IF('8D Report'!$C$6=\"\",\"\",'8D Report'!$C$6)",
        "G5": "=IF('8D Report'!$G$6=\"\",\"\",'8D Report'!$G$6)",
    }
    _style_kv_row(ws2, 4, 2, 3, 5, "Customer Ref. No.:", input_fill=FILL_WHITE)
    _style_kv_row(ws2, 4, 6, 7, 8, "Internal Ref. No.:", input_fill=FILL_WHITE)
    _style_kv_row(ws2, 5, 2, 3, 5, "Complaint Date:", input_fill=FILL_WHITE)
    _style_kv_row(ws2, 5, 6, 7, 8, "Report Status / Date:", input_fill=FILL_WHITE)
    for coord, formula in header_formulas.items():
        ws2[coord].value = formula

    # Block 1 scaffold (header row 7, metadata row 8, anchor caption row 9, visual anchor B10:H27)
    _style_section_bar(ws2, 7, 2, 2, "Attachment ID")
    _style_section_bar(ws2, 7, 3, 3, "Discipline")
    _style_section_bar(ws2, 7, 4, 5, "Description")
    _style_section_bar(ws2, 7, 6, 6, "Source / Evidence / Calc Ref")
    _style_section_bar(ws2, 7, 7, 8, "SHA-256 Digest")

    ws2.merge_cells("D8:E8")
    ws2.merge_cells("G8:H8")
    for c in range(2, 9):
        cell = ws2.cell(8, c)
        cell.fill = FILL_INPUT
        cell.border = BORDER_CELL
        cell.font = FONT_TEXT
        cell.alignment = ALIGN_TOP_LEFT
    ws2.row_dimensions[8].height = 30

    ws2.merge_cells("B9:H9")
    ws2["B9"].value = "Visual Evidence / Chart Anchor Zone (Proportional Image Embed)"
    ws2["B9"].font = FONT_MUTED
    ws2["B9"].fill = FILL_LABEL
    ws2["B9"].alignment = ALIGN_LEFT
    for c in range(2, 9):
        ws2.cell(9, c).border = BORDER_CELL
        ws2.cell(9, c).fill = FILL_LABEL
    ws2.row_dimensions[9].height = 18

    ws2.merge_cells("B10:H27")
    ws2["B10"].alignment = ALIGN_TOP_LEFT
    ws2["B10"].font = FONT_MUTED
    for r in range(10, 28):
        ws2.row_dimensions[r].height = 18
        for c in range(2, 9):
            ws2.cell(r, c).fill = FILL_ANCHOR
            ws2.cell(r, c).border = BORDER_CELL

    wb.save(out_path)
    wb.close()
    return {
        "file": out_path.name,
        "language": "en",
        "artifact_type": "8d_report",
        "assigned_skill": "8d-vda-aiag-excel-suite",
        "primary_sheet": "8D Report",
        "text_sheet": "8D Report",
        "attachments_sheet": "Attachments",
        "readonly_system_sheets": [],
        "attachment_layout": {
            "header_formulas": header_formulas,
            "first_header_row": 7,
            "first_meta_row": 8,
            "first_caption_row": 9,
            "first_anchor_start_row": 10,
            "anchor_row_span": 18,
            "block_stride_rows": 22,
            "anchor_start_col": "B",
            "anchor_end_col": "H",
        },
        "fields": {
            "customer_ref": "C4",
            "internal_ref": "G4",
            "title": "C5",
            "part_number_rev": "G5",
            "complaint_date": "C6",
            "status_date": "G6",
            "complaint_type": "C7",
            "safety_relevant": "G7",
            "customer": "C8",
            "production_site": "G8",
            "d0_era_escalation": "C11",
            "d1_team_lead": "C14",
            "d1_team_members": "C15",
            "d2_customer_problem": "C18",
            "d2_internal_5w2h_is_is_not": "C19",
            "d2_quantities_msa": "C20",
            "d3_containment_balance": "C23",
            "d3_clean_point": "C24",
            "d3_implemented_date": "G24",
            "d4_rco_technical": "C27",
            "d4_rco_systemic": "C28",
            "d4_rce_technical": "C29",
            "d4_rce_systemic": "C30",
            "d4_verification_proof": "C31",
            "d5_pca_occurrence": "C34",
            "d5_pca_escape_red_rabbit": "C35",
            "d5_ppa_ppap_status": "C36",
            "d6_implementation_summary": "C39",
            "d6_statistical_proof": "C40",
            "d6_d3_exit_date": "G40",
            "d7_pfmea_cp_updates": "C43",
            "d7_read_across_lessons": "C44",
            "d8_closure_recognition": "C47",
            "d8_signoff_date": "G47",
        },
    }


def build_five_why_template(out_path: Path) -> dict[str, Any]:
    wb = openpyxl.Workbook()
    _set_props(wb, "AIAG-VDA 3-Legged 5-Why Analysis Template (EN)", "Occurrence, Escape & Systemic 5-Why")
    ws = wb.active
    cols = {"A": 2, "B": 18, "C": 44, "D": 18, "E": 18, "F": 18, "G": 22}
    _configure_sheet_base(ws, "3-Legged 5-Why", cols)
    _style_banner(
        ws,
        7,
        "3-LEGGED 5-WHY ROOT CAUSE ANALYSIS (OCCURRENCE / ESCAPE / SYSTEMIC)",
        "Enforces AIAG-VDA / CQI-20 Evidence Links and Bottom-Up Reverse-Logic Verification ('Because Why N, therefore Why N-1').",
    )

    _style_kv_row(ws, 4, 2, 3, 5, "Case ID:")
    _style_kv_row(ws, 4, 6, 7, 7, "Analysis Date:")
    _style_kv_row(ws, 5, 2, 3, 5, "Problem Statement (D2):", height=34)
    _style_kv_row(ws, 5, 6, 7, 7, "Lead Engineer:", height=34)

    dv_rev = DataValidation(type="list", formula1='"PASS,FAIL"', allow_blank=True)
    ws.add_data_validation(dv_rev)

    def _build_leg(start_row: int, title: str, tech_label: str, sys_label: str) -> None:
        _style_section_bar(ws, start_row, 2, 7, title)
        hdr = start_row + 1
        ws.cell(hdr, 2, "Step").font = FONT_LABEL
        ws.merge_cells(start_row=hdr, start_column=3, end_row=hdr, end_column=5)
        ws.cell(hdr, 3, "Causal Statement (Verify Physical / Process Evidence)").font = FONT_LABEL
        ws.cell(hdr, 6, "Evidence ID").font = FONT_LABEL
        ws.cell(hdr, 7, "Reverse Logic (PASS/FAIL)").font = FONT_LABEL
        for c in range(2, 8):
            ws.cell(hdr, c).fill = FILL_LABEL
            ws.cell(hdr, c).border = BORDER_CELL
            ws.cell(hdr, c).alignment = ALIGN_CENTER if c in (2, 6, 7) else ALIGN_LEFT
        ws.row_dimensions[hdr].height = 22
        for w in range(1, 6):
            r = hdr + w
            ws.cell(r, 2, f"Why {w}").font = FONT_LABEL
            ws.cell(r, 2).fill = FILL_LABEL
            ws.cell(r, 2).alignment = ALIGN_CENTER
            ws.cell(r, 2).border = BORDER_CELL
            ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
            for c in range(3, 8):
                cell = ws.cell(r, c)
                cell.fill = FILL_INPUT
                cell.border = BORDER_CELL
                cell.font = FONT_TEXT
                cell.alignment = ALIGN_CENTER if c in (6, 7) else ALIGN_LEFT
            dv_rev.add(f"G{r}")
            ws.row_dimensions[r].height = 26
        _style_kv_row(ws, hdr + 6, 2, 3, 7, tech_label, height=30)
        _style_kv_row(ws, hdr + 7, 2, 3, 7, sys_label, height=30)

    _build_leg(7, "LEG 1 - OCCURRENCE (Why did the defect occur in manufacturing/design?)", "Occ. Technical Root Cause:", "Occ. Systemic Root Cause:")
    _build_leg(16, "LEG 2 - ESCAPE / NON-DETECTION (Why did controls fail to detect it?)", "Escape Technical Root Cause:", "Escape Systemic Root Cause:")
    _build_leg(25, "LEG 3 - SYSTEMIC QMS PREVENTION (Why did the management system allow the gap?)", "Systemic Root Cause:", "Systemic Preventive Action:")

    wb.save(out_path)
    wb.close()
    return {
        "file": out_path.name,
        "language": "en",
        "artifact_type": "five_why",
        "assigned_skill": "8d-vda-aiag-excel-suite",
        "primary_sheet": "3-Legged 5-Why",
        "readonly_system_sheets": [],
        "fields": {
            "case_id": "C4",
            "analysis_date": "G4",
            "problem_statement": "C5",
            "lead_engineer": "G5",
            **{f"occ_why{i}": f"C{8 + i}" for i in range(1, 6)},
            **{f"occ_ev{i}": f"F{8 + i}" for i in range(1, 6)},
            **{f"occ_rev{i}": f"G{8 + i}" for i in range(1, 6)},
            "occ_technical_rc": "C14",
            "occ_systemic_rc": "C15",
            **{f"det_why{i}": f"C{17 + i}" for i in range(1, 6)},
            **{f"det_ev{i}": f"F{17 + i}" for i in range(1, 6)},
            **{f"det_rev{i}": f"G{17 + i}" for i in range(1, 6)},
            "esc_technical_rc": "C23",
            "esc_systemic_rc": "C24",
            **{f"sys_why{i}": f"C{26 + i}" for i in range(1, 6)},
            **{f"sys_ev{i}": f"F{26 + i}" for i in range(1, 6)},
            **{f"sys_rev{i}": f"G{26 + i}" for i in range(1, 6)},
            "sys_root_cause": "C32",
            "sys_preventive_action": "C33",
        },
    }


def build_ishikawa_template(out_path: Path) -> dict[str, Any]:
    wb = openpyxl.Workbook()
    _set_props(wb, "VDA/AIAG 6M Ishikawa & Evidence Governance Template (EN)", "6M Root Cause Matrix")
    ws = wb.active
    cols = {"A": 2, "B": 22, "C": 40, "D": 18, "E": 34, "F": 12, "G": 16}
    _configure_sheet_base(ws, "6M Ishikawa Matrix", cols)
    _style_banner(
        ws,
        7,
        "6M ISHIKAWA CAUSE-AND-EFFECT & EVIDENCE GOVERNANCE MATRIX",
        "Enforces 6M Blindspot Rule: >= 2 LOW-evidence or empty 6M categories trigger a mandatory D4 Gap Report.",
    )

    _style_kv_row(ws, 4, 2, 3, 5, "Case ID:")
    _style_kv_row(ws, 4, 6, 7, 7, "Date:")
    _style_kv_row(ws, 5, 2, 3, 7, "Problem Statement (Effect):", height=30)

    _style_section_bar(ws, 7, 2, 7, "6M Candidate Causes & Verification Matrix")
    headers = [(2, "6M Category"), (3, "Potential Cause"), (4, "Evidence Coverage"), (5, "Verification Test"), (6, "Verified"), (7, "Evidence ID")]
    for c, label in headers:
        cell = ws.cell(8, c, label)
        cell.font = FONT_LABEL
        cell.fill = FILL_LABEL
        cell.border = BORDER_CELL
        cell.alignment = ALIGN_CENTER if c in (4, 6, 7) else ALIGN_LEFT
    ws.row_dimensions[8].height = 22

    dv_cov = DataValidation(type="list", formula1='"HIGH,MEDIUM,LOW"', allow_blank=True)
    dv_ver = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
    ws.add_data_validation(dv_cov)
    ws.add_data_validation(dv_ver)

    categories = [
        ("Man", 9),
        ("Machine", 14),
        ("Method", 19),
        ("Material", 24),
        ("Measurement", 29),
        ("Milieu / Management", 34),
    ]
    for cat_name, start_r in categories:
        for offset in range(4):
            r = start_r + offset
            ws.cell(r, 2, cat_name if offset == 0 else "").font = FONT_LABEL
            ws.cell(r, 2).fill = FILL_LABEL
            ws.cell(r, 2).border = BORDER_CELL
            ws.cell(r, 2).alignment = ALIGN_LEFT
            for c in range(3, 8):
                cell = ws.cell(r, c)
                cell.fill = FILL_INPUT
                cell.border = BORDER_CELL
                cell.font = FONT_TEXT
                cell.alignment = ALIGN_CENTER if c in (4, 6, 7) else ALIGN_LEFT
            dv_cov.add(f"D{r}")
            dv_ver.add(f"F{r}")
            ws.row_dimensions[r].height = 22
        sep = start_r + 4
        if sep < 39:
            ws.row_dimensions[sep].height = 6

    _style_section_bar(ws, 39, 2, 7, "6M Evidence Governance Summary (Auto-Calculated)")
    _style_kv_row(ws, 40, 2, 3, 7, "Count of LOW-Evidence Entries:")
    ws["C40"].value = '=COUNTIF(D9:D37,"LOW")'
    ws["C40"].fill = FILL_WHITE
    _style_kv_row(ws, 41, 2, 3, 7, "Count of Verified Causes (Y):")
    ws["C41"].value = '=COUNTIF(F9:F37,"Y")'
    ws["C41"].fill = FILL_WHITE
    _style_kv_row(ws, 42, 2, 3, 7, "6M Blindspot Governance Status:")
    gap_terms = "+".join(
        f'IF(OR(COUNTA(C{s}:C{s+3})=0,COUNTIF(D{s}:D{s+3},"HIGH")+COUNTIF(D{s}:D{s+3},"MEDIUM")=0),1,0)'
        for _, s in categories
    )
    ws["C42"].value = f'=IF(({gap_terms})>=2,"GAP REPORT REQUIRED","OK")'
    ws["C42"].fill = FILL_WHITE

    wb.save(out_path)
    wb.close()
    return {
        "file": out_path.name,
        "language": "en",
        "artifact_type": "ishikawa",
        "assigned_skill": "8d-vda-aiag-excel-suite",
        "primary_sheet": "6M Ishikawa Matrix",
        "readonly_system_sheets": [],
        "fields": {
            "case_id": "C4",
            "date": "G4",
            "problem_title": "C5",
            "man_start_row": 9,
            "machine_start_row": 14,
            "method_start_row": 19,
            "material_start_row": 24,
            "measurement_start_row": 29,
            "milieu_start_row": 34,
            "max_rows_per_category": 4,
            "cause_col": "C",
            "evidence_col": "D",
            "test_col": "E",
            "verified_col": "F",
            "ev_id_col": "G",
        },
    }


def build_quality_alert_template(out_path: Path) -> dict[str, Any]:
    wb = openpyxl.Workbook()
    _set_props(wb, "VDA/AIAG Quality Alert & Containment Notice Template (EN)", "Shopfloor Quality Alert")
    ws = wb.active
    cols = {"A": 2, "B": 18, "C": 22, "D": 18, "E": 4, "F": 18, "G": 22, "H": 18}
    _configure_sheet_base(ws, "Quality Alert", cols)
    _style_banner(
        ws,
        8,
        "SHOPFLOOR QUALITY ALERT & IMMEDIATE CONTAINMENT NOTICE",
        "Standardized One-Page Visual Containment Brief (Zero Employee Blame — Focus on Part Characteristic, Detection & Clean Point).",
    )

    _style_kv_row(ws, 4, 2, 3, 4, "Quality Alert ID:")
    _style_kv_row(ws, 4, 6, 7, 8, "Linked 8D Case Ref.:")
    _style_kv_row(ws, 5, 2, 3, 4, "Part Number / Name:")
    _style_kv_row(ws, 5, 6, 7, 8, "Effective Date:")
    _style_kv_row(ws, 6, 2, 3, 4, "Containment Owner:")
    _style_kv_row(ws, 6, 6, 7, 8, "Clean Point / Lot ID:")
    _style_kv_row(ws, 8, 2, 3, 8, "Defect Description & Failure Criteria:", height=42)

    _style_section_bar(ws, 10, 2, 4, "OK REFERENCE (Good Part Standard)")
    _style_section_bar(ws, 10, 6, 8, "NOK DEFECT STANDARD (Reject & Quarantine)")
    ws.merge_cells("B11:D22")
    ws.merge_cells("F11:H22")
    ws["B11"].value = "[Embed OK Reference Photo]"
    ws["F11"].value = "[Embed NOK Defect Photo]"
    for coord in ("B11", "F11"):
        ws[coord].font = FONT_MUTED
        ws[coord].alignment = ALIGN_TOP_LEFT
    for r in range(11, 23):
        ws.row_dimensions[r].height = 18
        for c in (2, 3, 4, 6, 7, 8):
            ws.cell(r, c).fill = FILL_ANCHOR
            ws.cell(r, c).border = BORDER_CELL

    _style_kv_row(ws, 24, 2, 3, 8, "Immediate Containment Scope (Plant / WH / Transit):", height=38)
    _style_kv_row(ws, 26, 2, 3, 8, "100% Sorting / Inspection Instructions & Gage:", height=44)
    _style_kv_row(ws, 28, 2, 3, 8, "Clean Point Marking & Quarantine Handling:", height=34)

    wb.save(out_path)
    wb.close()
    return {
        "file": out_path.name,
        "language": "en",
        "artifact_type": "quality_alert",
        "assigned_skill": "8d-vda-aiag-excel-suite",
        "primary_sheet": "Quality Alert",
        "readonly_system_sheets": [],
        "fields": {
            "alert_id": "C4",
            "case_ref": "G4",
            "part_number": "C5",
            "effective_date": "G5",
            "owner": "C6",
            "clean_point_id": "G6",
            "defect_description": "C8",
            "ok_photo_anchor": "B11",
            "nok_photo_anchor": "F11",
            "immediate_containment": "C24",
            "sorting_instructions": "C26",
            "process_briefing_note": "C28",
        },
    }


def build_risk_assessment_template(out_path: Path) -> dict[str, Any]:
    wb = openpyxl.Workbook()
    _set_props(wb, "Automotive 4-Module Risk Assessment Template (EN)", "VDA PSCR / ISO 31000 / AIAG-VDA 5x5")

    # Module 1 - 5x5 Matrix
    ws1 = wb.active
    cols1 = {"A": 2, "B": 24, "C": 16, "D": 16, "E": 14, "F": 16, "G": 42, "H": 16}
    _configure_sheet_base(ws1, "Module 1 - 5x5 Matrix", cols1)
    _style_banner(
        ws1,
        8,
        "AUTOMOTIVE RISK ASSESSMENT - MODULE 1: 5x5 SEVERITY x PROBABILITY MATRIX",
        "Aligned with ISO 31000 & VDA PSCR. Runs independently WITHOUT quantity/N0/Clean Point inputs. Approval: PENDING_HUMAN_REVIEW.",
    )
    _style_kv_row(ws1, 4, 2, 3, 5, "Case ID:")
    _style_kv_row(ws1, 4, 6, 7, 8, "Part / System:")
    _style_kv_row(ws1, 5, 2, 3, 5, "Assessment Title:")
    _style_kv_row(ws1, 5, 6, 7, 8, "Assessment Date:")
    _style_kv_row(ws1, 6, 2, 3, 5, "Assessor Team:")
    _style_kv_row(ws1, 6, 6, 7, 8, "Approval Status:")
    ws1["G6"].value = "PENDING_HUMAN_REVIEW"

    _style_section_bar(ws1, 8, 2, 8, "5x5 Qualitative Risk Matrix (1-4 LOW | 5-9 MEDIUM | 10-15 HIGH | 16-25 VERY_HIGH)")
    m1_headers = [(2, "Dimension"), (3, "Probability (1-5)"), (4, "Severity (1-5)"), (5, "Risk Score"), (6, "Risk Band"), (7, "Rationale & Criterion Ref"), (8, "Source IDs")]
    for c, lbl in m1_headers:
        cell = ws1.cell(9, c, lbl)
        cell.font = FONT_LABEL
        cell.fill = FILL_LABEL
        cell.border = BORDER_CELL
        cell.alignment = ALIGN_CENTER if c in (3, 4, 5, 6, 8) else ALIGN_LEFT
    ws1.row_dimensions[9].height = 24

    for row, dim in [(10, "People"), (11, "Product Function"), (12, "Customer Production"), (13, "Legal-Compliance")]:
        ws1.cell(row, 2, dim).font = FONT_LABEL
        ws1.cell(row, 2).fill = FILL_LABEL
        ws1.cell(row, 2).border = BORDER_CELL
        ws1.cell(row, 2).alignment = ALIGN_LEFT
        for c in range(3, 9):
            cell = ws1.cell(row, c)
            cell.fill = FILL_WHITE if c in (5, 6) else FILL_INPUT
            cell.border = BORDER_CELL
            cell.font = FONT_TEXT
            cell.alignment = ALIGN_CENTER if c in (3, 4, 5, 6, 8) else ALIGN_LEFT
        ws1.cell(row, 5, f'=IF(OR(C{row}="",D{row}=""),"",C{row}*D{row})')
        ws1.cell(row, 6, f'=IF(E{row}="","",IF(E{row}>=16,"VERY_HIGH",IF(E{row}>=10,"HIGH",IF(E{row}>=5,"MEDIUM","LOW"))))')
        ws1.row_dimensions[row].height = 30

    # Module 2 - Occurrence & Wilson
    ws2 = wb.create_sheet("Module 2 - Occurrence & Wilson")
    cols2 = {"A": 2, "B": 28, "C": 20, "D": 20, "E": 20, "F": 34, "G": 18}
    _configure_sheet_base(ws2, "Module 2 - Occurrence & Wilson", cols2)
    _style_banner(
        ws2,
        7,
        "MODULE 2 - CONDITIONAL PROBABILITY CHAINS & 95% WILSON LOWER BOUND",
        "FMEA S/O/D (1-10) are ordinal ranks only (FMEA_ORDINAL_ONLY) and MUST NEVER be multiplied as numerical probabilities.",
    )
    _style_section_bar(ws2, 4, 2, 7, "Probability Chain Nodes (Observed / Validated Conditional Rates Only)")
    for c, lbl in [(2, "Chain / Factor"), (3, "Input Type"), (4, "Probability (0-1)"), (5, "Projected Qty"), (6, "Validation Reference"), (7, "Status")]:
        cell = ws2.cell(5, c, lbl)
        cell.font = FONT_LABEL
        cell.fill = FILL_LABEL
        cell.border = BORDER_CELL
        cell.alignment = ALIGN_CENTER if c in (3, 4, 5, 7) else ALIGN_LEFT
    ws2.row_dimensions[5].height = 22
    for r in range(6, 11):
        for c in range(2, 8):
            cell = ws2.cell(r, c)
            cell.fill = FILL_INPUT
            cell.border = BORDER_CELL
            cell.font = FONT_TEXT
            cell.alignment = ALIGN_LEFT
        ws2.row_dimensions[r].height = 22

    _style_section_bar(ws2, 12, 2, 7, "Detection Model & One-Sided 95% Wilson Lower Bound Cap")
    _style_kv_row(ws2, 14, 2, 3, 7, "Challenge Trial Sample Size (n):")
    _style_kv_row(ws2, 15, 2, 3, 7, "Challenge Trial Detected (k):")
    _style_kv_row(ws2, 16, 2, 3, 7, "Claimed Detection Rate (eta_claim):")
    _style_kv_row(ws2, 17, 2, 3, 7, "One-Sided 95% Wilson Lower Bound:")
    _style_kv_row(ws2, 18, 2, 3, 7, "Effective Detection Credit (eta_used):")
    _style_kv_row(ws2, 19, 2, 3, 7, "FMEA Ordinal Guardrail Status:")
    ws2["C19"].value = "FMEA_ORDINAL_ONLY"

    # Module 3 - Containment
    ws3 = wb.create_sheet("Module 3 - Containment")
    cols3 = {"A": 2, "B": 28, "C": 18, "D": 22, "E": 28, "F": 18}
    _configure_sheet_base(ws3, "Module 3 - Containment", cols3)
    _style_banner(
        ws3,
        6,
        "MODULE 3 - SUPPLY-CHAIN CONTAINMENT MASS BALANCE (DISJOINT POPULATIONS)",
        "Overcount (Total Accounted > N0) is deterministically rejected. Unallocated balance is NOT assumed to be field exposure.",
    )
    _style_kv_row(ws3, 4, 2, 3, 6, "Suspect Population N0 (Base Unit):")
    _style_section_bar(ws3, 6, 2, 6, "Disjoint Inventory Breakdown")
    for row, loc in [(7, "Plant Stock"), (8, "Warehouse / Consolidation"), (9, "In-Transit Stock"), (10, "Customer / OEM Plant Stock"), (11, "Field / Dealer / Aftermarket")]:
        _style_kv_row(ws3, row, 2, 3, 6, f"{loc} Quantity:")
    _style_kv_row(ws3, 12, 2, 3, 6, "Total Accounted Quantity:", input_fill=FILL_WHITE)
    ws3["C12"].value = "=SUM(C7:C11)"
    _style_kv_row(ws3, 13, 2, 3, 6, "Unallocated Arithmetic Balance:", input_fill=FILL_WHITE)
    ws3["C13"].value = '=IF(C4="","",C4-C12)'

    # Module 4 - PSCR Decision Gate
    ws4 = wb.create_sheet("Module 4 - PSCR Decision Gate")
    cols4 = {"A": 2, "B": 32, "C": 44, "D": 20}
    _configure_sheet_base(ws4, "Module 4 - PSCR Decision Gate", cols4)
    _style_banner(
        ws4,
        4,
        "MODULE 4 - PRODUCT SAFETY & CONFORMITY (PSCR) ESCALATION GATE",
        "Mandatory Human Sign-Off Required. Automated release or field recall decisions are strictly prohibited.",
    )
    _style_kv_row(ws4, 4, 2, 3, 4, "Highest People / Legal-Compliance Risk Band:")
    _style_kv_row(ws4, 5, 2, 3, 4, "PSCR Escalation Required (Y/N):")
    _style_kv_row(ws4, 6, 2, 3, 4, "Required Notification Roles:")
    ws4["C6"].value = "Plant Management / Corporate Quality & PSCR"
    _style_kv_row(ws4, 7, 2, 3, 4, "Automated Release Decision:")
    ws4["C7"].value = "NOT_PERFORMED"
    _style_kv_row(ws4, 8, 2, 3, 4, "Automated Field Recall Decision:")
    ws4["C8"].value = "NOT_PERFORMED"
    _style_kv_row(ws4, 9, 2, 3, 4, "Human Approval Status:")
    ws4["C9"].value = "PENDING_HUMAN_REVIEW"
    _style_kv_row(ws4, 10, 2, 3, 4, "Reviewer Sign-Off (Name & Date):")

    wb.save(out_path)
    wb.close()
    return {
        "file": out_path.name,
        "language": "en",
        "artifact_type": "risk_assessment",
        "assigned_skill": "automotive-risk-assessment-v3",
        "primary_sheet": "Module 1 - 5x5 Matrix",
        "readonly_system_sheets": [],
        "fields": {
            "managed_by": "risk_excel_generator_v3_1.py",
            "schema_version": "2.0",
            "module1_sheet": "Module 1 - 5x5 Matrix",
            "module2_sheet": "Module 2 - Occurrence & Wilson",
            "module3_sheet": "Module 3 - Containment",
            "module4_sheet": "Module 4 - PSCR Decision Gate",
            "case_id": "C4",
            "title": "C5",
            "part_system": "G4",
            "assessment_date": "G5",
            "assessor_team": "C6",
            "approval_status": "G6",
            "dimension_rows": {"People": 10, "Product Function": 11, "Customer Production": 12, "Legal-Compliance": 13},
        },
    }


def verify_xlsx(path: str | Path) -> dict[str, Any]:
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
        sheets = wb.sheetnames
        wb.close()
        return {"status": "PACKAGE_CHECK_PASSED", "sheets": sheets}
    except Exception as exc:
        return {"status": "PACKAGE_CHECK_FAILED", "error": str(exc)}


def dual_pass_audit(path: Path) -> dict[str, Any]:
    wb_f = openpyxl.load_workbook(path, keep_vba=False, data_only=False)
    wb_v = openpyxl.load_workbook(path, keep_vba=False, data_only=True)
    formula_errors: list[str] = []
    merged_safety: dict[str, list[str]] = {}
    for s in wb_f.sheetnames:
        ws_f, ws_v = wb_f[s], wb_v[s]
        merged_safety[s] = sorted(str(r) for r in ws_f.merged_cells.ranges)
        for row in ws_f.iter_rows():
            for c in row:
                for tag, val in (("formula", c.value), ("cached", ws_v[c.coordinate].value)):
                    if isinstance(val, str) and any(err in val for err in EXCEL_ERRORS):
                        formula_errors.append(f"{s}!{c.coordinate}({tag}):{val}")
    sheets = wb_f.sheetnames
    wb_f.close()
    wb_v.close()
    return {
        "sheets": sheets,
        "merged_cell_safety": merged_safety,
        "formula_error_count": len(formula_errors),
        "formula_errors": formula_errors,
    }


def main() -> int:
    REFS_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

    builders = {
        "8d_en": ("VDA_AIAG_8D_Report_Template_EN.xlsx", build_8d_report_template),
        "5w_en": ("AIAG_VDA_5Why_3Legged_Template_EN.xlsx", build_five_why_template),
        "ishikawa_en": ("VDA_AIAG_Ishikawa_6M_Template_EN.xlsx", build_ishikawa_template),
        "qa_en": ("VDA_AIAG_Quality_Alert_Template_EN.xlsx", build_quality_alert_template),
        "risk_assessment": ("Automotive_Risk_Assessment_Template_EN.xlsx", build_risk_assessment_template),
    }

    registry: dict[str, Any] = {
        "schema_version": "3.0",
        "author": "David Oertel",
        "license": "MIT",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "supported_languages": ["en"],
        "branding_policy": "Clean-room generic VDA/AIAG standard templates (English only, Slate palette, zero PII, zero logos, zero macros)",
        "templates": {},
    }

    all_ok = True
    for key, (fname, builder_fn) in builders.items():
        tpath = TEMPLATES_DIR / fname
        spec = builder_fn(tpath)
        audit = dual_pass_audit(tpath)
        vres = verify_xlsx(tpath)
        v_status = vres["status"]
        ok = audit["formula_error_count"] == 0 and v_status == "PACKAGE_CHECK_PASSED"
        if not ok:
            all_ok = False
        sha = hashlib.sha256(tpath.read_bytes()).hexdigest()
        print(f"[Template] {fname:46} | verify={v_status} | err={audit['formula_error_count']} | sheets={audit['sheets']}")
        registry["templates"][key] = {
            **spec,
            "relative_path": f"references/templates/{fname}",
            "sha256": sha,
            "size_bytes": tpath.stat().st_size,
            "sheets": audit["sheets"],
            "merged_cell_safety": audit["merged_cell_safety"],
            "verify_xlsx_status": v_status,
        }

    REGISTRY_PATH.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[Registry] Wrote {REGISTRY_PATH.relative_to(WORKSPACE_ROOT)}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

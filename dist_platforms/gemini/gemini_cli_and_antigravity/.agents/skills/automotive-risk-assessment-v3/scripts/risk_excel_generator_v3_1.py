#!/usr/bin/env python3
"""Clean-room 4-Module Automotive Risk Assessment Excel Generator v3.1 (ISO 31000 & VDA PSCR).

Core Invariants:
- 4 Independent Modules: Modules 1 (5x5 Matrix) & 2 (Probability Chains) operate WITHOUT quantity or N0.
- FMEA Guardrail: Ordinal S/O/D ranks (1-10) are marked FMEA_ORDINAL_ONLY and NEVER multiplied as probabilities.
- Containment Mass Balance: Rejects overcount (accounted > N0); separates case.quantity, chain.reference_quantity, case.n0.
- Detection Model: Caps effective detection credit via one-sided 95% Wilson lower bound on challenge trials.
- Human Decision Integrity: Stamps PENDING_HUMAN_REVIEW, NOT_PERFORMED for release and recall decisions.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import openpyxl

AUTHOR = "David Oertel"
LICENSE = "MIT"

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent


def resolve_default_template() -> Path:
    candidates = [
        SKILL_ROOT / "references" / "templates" / "Automotive_Risk_Assessment_Template_EN.xlsx",
        SKILL_ROOT.parent.parent / "references" / "templates" / "Automotive_Risk_Assessment_Template_EN.xlsx",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError("Cannot locate Automotive_Risk_Assessment_Template_EN.xlsx")


def wilson_lower(k: int, n: int, z: float = 1.6448536269514722) -> float:
    """One-sided 95% Wilson score lower confidence bound for binomial challenge trials."""
    if n <= 0:
        raise ValueError("Challenge trial sample size n must be positive.")
    if k < 0 or k > n:
        raise ValueError(f"Detected count k={k} must lie in [0, {n}].")
    if k == 0:
        return 0.0
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = p + z2 / (2.0 * n)
    margin = z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)
    return max(0.0, (center - margin) / denom)


def classify_5x5_band(score: int) -> str:
    if score >= 16:
        return "VERY_HIGH"
    if score >= 10:
        return "HIGH"
    if score >= 5:
        return "MEDIUM"
    return "LOW"


def verify_xlsx(path: str | Path) -> dict[str, Any]:
    """Verify OOXML ZIP CRC, XML parsability, workbook loading, and zero Excel formula errors."""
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
        errors: list[str] = []
        for sname in wb.sheetnames:
            ws = wb[sname]
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and any(
                        err in cell.value for err in ("#NAME?", "#REF!", "#VALUE!", "#DIV/0!", "#N/A")
                    ):
                        errors.append(f"{sname}!{cell.coordinate}:{cell.value}")
        sheets = wb.sheetnames
        wb.close()
        if errors:
            return {"status": "PACKAGE_CHECK_FAILED", "error": "formula_errors", "details": errors}
        return {"status": "PACKAGE_CHECK_PASSED", "sheets": sheets, "verifier": "ooxml_v3_1"}
    except Exception as exc:
        return {"status": "PACKAGE_CHECK_FAILED", "error": str(exc)}


def _safe_write(ws: openpyxl.worksheet.worksheet.Worksheet, coord: str, value: Any) -> None:
    if value is None:
        return
    for rng in ws.merged_cells.ranges:
        if coord in rng:
            ws.cell(rng.min_row, rng.min_col).value = value
            return
    ws[coord].value = value


VALID_CONTAINMENT_LOCATIONS = frozenset({"plant", "warehouse", "transit", "oem_plant", "field"})


def _normalize_location(raw: Any) -> str:
    loc = str(raw or "").strip().lower()
    if loc == "consignment":
        return "oem_plant"
    if loc not in VALID_CONTAINMENT_LOCATIONS:
        raise ValueError(
            f"Unsupported containment location {raw!r}. Allowed: {sorted(VALID_CONTAINMENT_LOCATIONS)} or 'consignment'."
        )
    return loc


def validate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate 4-module payload invariants without cross-contaminating quantity concepts."""
    case = payload.get("case") or {}
    if not case.get("id") or not case.get("title"):
        raise ValueError("Payload 'case' must provide non-empty 'id' and 'title'.")
    if not case.get("source_ids"):
        raise ValueError("Payload 'case.source_ids' must contain at least one verified source reference.")
    if not payload.get("sources"):
        raise ValueError("Payload 'sources' must contain at least one registered source entry.")

    modules = {
        "general_risk": True,
        "probability": False,
        "containment": False,
        "detection_model": False,
        **(payload.get("modules") or {}),
    }

    # Module 2 validation: FMEA ordinal prohibition and template node limit
    if modules["probability"]:
        total_nodes = 0
        for chain in payload.get("probability_chains", []):
            basis = str(chain.get("basis", "")).upper()
            if basis == "FMEA_ORDINAL_ONLY":
                raise ValueError(
                    "FMEA S/O/D ordinal scores (1-10) are forbidden in probability chains (FMEA_ORDINAL_ONLY)."
                )
            for node in chain.get("nodes", []):
                total_nodes += 1
                if total_nodes > 5:
                    raise ValueError(
                        "Module 2 template supports up to 5 conditional probability nodes without truncation."
                    )
                if str(node.get("input_type", "")).upper() == "FMEA_ORDINAL_ONLY":
                    raise ValueError(
                        "FMEA S/O/D ordinal score rejected inside conditional probability chain (FMEA_ORDINAL_ONLY)."
                    )
                prob = float(node.get("probability", 0.0))
                if not 0.0 <= prob <= 1.0:
                    raise ValueError(f"Conditional probability must be in [0, 1], got {prob}.")

    # Module 3 validation: Disjoint containment mass balance
    containment_summary: dict[str, Any] = {"active": modules["containment"]}
    if modules["containment"]:
        n0 = case.get("n0")
        if n0 is None or int(n0) <= 0:
            raise ValueError("Containment module requires explicit positive integer case.n0.")
        n0_int = int(n0)
        pop_nodes = payload.get("population", [])
        total_accounted = 0
        for node in pop_nodes:
            _normalize_location(node.get("location"))
            qty = int(node.get("quantity", 0))
            if qty < 0:
                raise ValueError(f"Containment population quantity cannot be negative (got {qty}).")
            total_accounted += qty
        if total_accounted > n0_int:
            raise ValueError(
                f"Containment overcount rejected: total accounted ({total_accounted}) > N0 ({n0_int})."
            )
        containment_summary.update(
            {
                "n0": n0_int,
                "total_accounted": total_accounted,
                "unallocated": n0_int - total_accounted,
            }
        )

    return {
        "modules": modules,
        "containment_summary": containment_summary,
    }


def evaluate_and_export(
    payload: dict[str, Any],
    output_path: Path | str,
    template_path: Path | str | None = None,
) -> dict[str, Any]:
    """Run deterministic 4-module evaluation, populate Excel workbook, and run verify_xlsx()."""
    checked = validate_payload(payload)
    modules = checked["modules"]

    tpl = Path(template_path) if template_path is not None else resolve_default_template()
    out = Path(output_path)
    if tpl.resolve() == out.resolve():
        raise ValueError(f"Refusing to overwrite template file directly: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.load_workbook(tpl, keep_vba=False)
    case = payload["case"]

    # Module 1: 5x5 Matrix (runs even with quantity=None, n0=None)
    ws1 = wb["Module 1 - 5x5 Matrix"]
    _safe_write(ws1, "C4", case.get("id"))
    _safe_write(ws1, "C5", case.get("title"))
    _safe_write(ws1, "G4", case.get("part_number", "[MISSING_DATA]"))
    _safe_write(ws1, "G5", case.get("assessment_date", ""))
    _safe_write(ws1, "C6", case.get("assessors", case.get("owner", "")))
    _safe_write(ws1, "G6", "PENDING_HUMAN_REVIEW")

    dim_rows = {
        "People": 10,
        "Product Function": 11,
        "Customer Production": 12,
        "Legal-Compliance": 13,
    }
    dim_bands: dict[str, str] = {}
    for risk_item in payload.get("risks", []):
        dim = risk_item.get("dimension")
        if dim in dim_rows:
            r = dim_rows[dim]
            p_val = int(risk_item["probability"])
            s_val = int(risk_item["severity"])
            if not (1 <= p_val <= 5 and 1 <= s_val <= 5):
                raise ValueError(f"5x5 ratings must lie in 1..5 for {dim} (P={p_val}, S={s_val}).")
            band = classify_5x5_band(p_val * s_val)
            dim_bands[dim] = band
            _safe_write(ws1, f"C{r}", p_val)
            _safe_write(ws1, f"D{r}", s_val)
            _safe_write(ws1, f"G{r}", risk_item.get("rationale", ""))
            _safe_write(ws1, f"H{r}", ", ".join(risk_item.get("source_ids", case["source_ids"])))

    # Module 2: Conditional Probability Chains & Wilson 95% Lower Bound
    ws2 = wb["Module 2 - Occurrence & Wilson"]
    row_cursor = 6
    if modules["probability"]:
        for chain in payload.get("probability_chains", []):
            ref_qty = chain.get("reference_quantity")
            for node in chain.get("nodes", []):
                if row_cursor > 10:
                    break
                prob = float(node.get("probability", 0.0))
                proj = round(prob * float(ref_qty), 4) if ref_qty is not None else ""
                _safe_write(ws2, f"B{row_cursor}", node.get("name", chain.get("name", "Chain Step")))
                _safe_write(ws2, f"C{row_cursor}", node.get("input_type", "OBSERVED_RATE"))
                _safe_write(ws2, f"D{row_cursor}", round(prob, 6))
                _safe_write(ws2, f"E{row_cursor}", proj)
                _safe_write(ws2, f"F{row_cursor}", node.get("source_id", ", ".join(case["source_ids"])))
                _safe_write(ws2, f"G{row_cursor}", "VALIDATED")
                row_cursor += 1

    wilson_results: list[dict[str, Any]] = []
    combined_eta_used: float | None = None
    if modules["detection_model"]:
        cohorts = payload.get("cohorts", [])
        if not cohorts:
            raise ValueError("Detection model module active but 'cohorts' list is empty.")
        escape_prob = 1.0
        for idx, station in enumerate(cohorts, start=1):
            validated = bool(station.get("validated", False))
            rep = bool(station.get("representative", False))
            cond_val = bool(station.get("conditional_validated", False))
            n_trials = int(station.get("trial_n", 0) or 0)
            k_detected = int(station.get("trial_k", 0) or 0)
            eta_claim = float(station.get("eta_claim", 0.0) or 0.0)
            w_low = wilson_lower(k_detected, n_trials) if n_trials > 0 else 0.0
            eta_used = min(eta_claim, w_low) if (validated and rep and cond_val and n_trials > 0) else 0.0
            escape_prob *= (1.0 - eta_used)
            wilson_results.append(
                {
                    "station": station.get("name", f"Detection Station {idx}"),
                    "trial_n": n_trials,
                    "trial_k": k_detected,
                    "eta_claim": round(eta_claim, 6),
                    "wilson_95_lower_bound": round(w_low, 6),
                    "eta_used": round(eta_used, 6),
                }
            )
        combined_eta_used = round(1.0 - escape_prob, 6)
        primary = wilson_results[0]
        _safe_write(ws2, "C14", sum(s["trial_n"] for s in wilson_results))
        _safe_write(ws2, "C15", sum(s["trial_k"] for s in wilson_results))
        _safe_write(ws2, "C16", primary["eta_claim"])
        _safe_write(ws2, "C17", min(s["wilson_95_lower_bound"] for s in wilson_results))
        _safe_write(ws2, "C18", combined_eta_used)
    _safe_write(ws2, "C19", "FMEA_ORDINAL_ONLY")

    # Module 3: Supply-Chain Containment Mass Balance
    ws3 = wb["Module 3 - Containment"]
    if modules["containment"]:
        _safe_write(ws3, "C4", checked["containment_summary"]["n0"])
        bucket_map = {
            "plant": 7,
            "warehouse": 8,
            "transit": 9,
            "oem_plant": 10,
            "field": 11,
        }
        totals = {k: 0 for k in bucket_map}
        for node in payload.get("population", []):
            loc = _normalize_location(node.get("location"))
            totals[loc] += int(node.get("quantity", 0))
        for loc, r in bucket_map.items():
            _safe_write(ws3, f"C{r}", totals[loc])

    # Module 4: PSCR Escalation Decision Gate
    people_band = dim_bands.get("People", "LOW")
    legal_band = dim_bands.get("Legal-Compliance", "LOW")
    band_rank = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "VERY_HIGH": 4}
    highest_pl = people_band if band_rank[people_band] >= band_rank[legal_band] else legal_band
    pscr_required = highest_pl in ("HIGH", "VERY_HIGH") or str(case.get("people_safety", "")).upper() in (
        "HIGH",
        "VERY_HIGH",
        "ORANGE",
        "RED",
        "TRUE",
    )

    ws4 = wb["Module 4 - PSCR Decision Gate"]
    _safe_write(ws4, "C4", highest_pl)
    _safe_write(ws4, "C5", "YES" if pscr_required else "NO")
    _safe_write(ws4, "C6", "Plant Management / Corporate Quality & PSCR")
    _safe_write(ws4, "C7", "NOT_PERFORMED")
    _safe_write(ws4, "C8", "NOT_PERFORMED")
    _safe_write(ws4, "C9", "PENDING_HUMAN_REVIEW")
    _safe_write(ws4, "C10", case.get("safety_assessment_ref", "Pending Human Sign-Off"))

    wb.save(out)
    wb.close()

    check = verify_xlsx(out)
    if check["status"] != "PACKAGE_CHECK_PASSED":
        raise RuntimeError(f"Generated Risk Assessment workbook failed verify_xlsx(): {check}")

    return {
        "output_path": str(out),
        "verify_xlsx": check,
        "modules_active": modules,
        "dimension_bands": dim_bands,
        "highest_people_legal_band": highest_pl,
        "pscr_escalation_required": pscr_required,
        "approval_status": "PENDING_HUMAN_REVIEW",
        "release_decision": "NOT_PERFORMED",
        "recall_decision": "NOT_PERFORMED",
        "containment_summary": checked["containment_summary"],
        "wilson_results": wilson_results,
        "combined_eta_used": combined_eta_used,
    }


def reexport_existing_xlsx(src_xlsx: Path | str, out_xlsx: Path | str) -> dict[str, Any]:
    """Re-save an existing workbook cleanly without overwriting source and verify OOXML integrity."""
    src = Path(src_xlsx)
    dst = Path(out_xlsx)
    if not src.is_file():
        raise FileNotFoundError(f"Source workbook not found: {src}")
    if src.resolve() == dst.resolve():
        raise ValueError(f"Re-export output must not overwrite input workbook: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(src, keep_vba=False)
    wb.save(dst)
    wb.close()
    check = verify_xlsx(dst)
    if check["status"] != "PACKAGE_CHECK_PASSED":
        raise RuntimeError(f"Re-exported workbook failed verify_xlsx(): {check}")
    return {"source_path": str(src), "output_path": str(dst), "verify_xlsx": check}

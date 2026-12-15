"""Deterministic VDA Volume 8D (2018) report auditor & scorer across 12 columns and 21+ SQE triggers.

Includes extended checks for:
- D3 physical clean-point part/container marking (`d3_clean_point_marking`)
- D4 Escape Point Control Plan binding (`d4_escape_cp_reference`)
- D6 `PROPOSED`-only action block (`d6_has_proposed_only_actions`)
- D7 PFMEA ID/revision (`d7_fmea_revision`) & horizontal Read-Across (`d7_read_across_done`)

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from case_kb_manager import FUTURE_TENSE_RE, HUMAN_ERROR_RE, TRAINING_ONLY_RE

AUTHOR = "drgoyo"
LICENSE = "MIT"


def _default_rubric_path() -> Path:
    base = Path(__file__).resolve().parent.parent
    for cand in (
        base / "references" / "vda_8d_assessment_rubric.json",
        base.parent.parent / "references" / "vda_8d_assessment_rubric.json",
    ):
        if cand.exists():
            return cand
    raise FileNotFoundError("Cannot locate references/vda_8d_assessment_rubric.json")


def load_rubric(path: Path | str | None = None) -> dict[str, Any]:
    """Load VDA Volume 8D assessment rubric JSON."""
    p = Path(path) if path is not None else _default_rubric_path()
    return json.loads(p.read_text(encoding="utf-8"))


def score_8d_report(
    report: dict[str, Any],
    rubric_path: Path | str | None = None,
) -> dict[str, Any]:
    """Score any supplier or internal 8D report using VDA 2-stage Basic (OK/NOK) + Excellence (%) logic."""
    rubric = load_rubric(rubric_path)
    columns = rubric["columns_12"]
    fired_triggers: list[dict[str, str]] = []
    extended_checks: list[dict[str, Any]] = []
    col_results: dict[str, dict[str, Any]] = {}

    def _eval_col(col: str, ok_cond: bool, exc_score: int, fail_trigger_id: str | None = None) -> None:
        col_results[col] = {
            "basic": "OK" if ok_cond else "NOK",
            "excellence_pct": max(0, min(100, int(exc_score))),
        }
        if not ok_cond and fail_trigger_id:
            match = next((t for t in rubric["sqe_21_triggers"] if t["id"] == fail_trigger_id), None)
            if match:
                fired_triggers.append(match)

    _eval_col(
        "General",
        bool(report.get("part_number") and report.get("report_date")),
        100 if report.get("safety_assessed") else 60,
        "SQE-02",
    )
    _eval_col(
        "D1",
        bool(report.get("d1_champion") and len(report.get("d1_team", [])) >= 2),
        100 if len(report.get("d1_team", [])) >= 3 else 70,
        "SQE-03",
    )

    d2_text = str(report.get("d2_problem", ""))
    d2_ok = bool(d2_text.strip() and report.get("d2_msa_verified"))
    _eval_col(
        "D2",
        d2_ok,
        100 if (d2_ok and report.get("d2_kt_is_is_not")) else (65 if d2_text else 20),
        "SQE-06" if not report.get("d2_msa_verified") else "SQE-04",
    )

    d3_text = str(report.get("d3_containment", ""))
    d3_balanced = bool(report.get("d3_balance_closed")) and bool(report.get("d3_clean_point"))
    d3_future = bool(d3_text and FUTURE_TENSE_RE.search(d3_text))
    cp_marking_ok = bool(report.get("d3_clean_point_marking", True)) if "d3_clean_point_marking" in report else bool(report.get("d3_clean_point"))
    if "d3_clean_point_marking" in report and not report.get("d3_clean_point_marking"):
        extended_checks.append(
            {
                "check": "D3_PHYSICAL_CLEAN_POINT_MARKING",
                "status": "NOK",
                "detail": "Physical OK part/container marking method missing on D3 Clean Point.",
            }
        )
    d3_ok = bool(d3_text.strip()) and d3_balanced and not d3_future and cp_marking_ok
    if d3_future:
        _eval_col("D3", False, 20, "SQE-07")
    elif not d3_balanced or not cp_marking_ok:
        _eval_col("D3", False, 35, "SQE-08")
    else:
        _eval_col("D3", d3_ok, 100 if report.get("d3_rework_risk_checked") else 80, "SQE-09")

    d4_o = str(report.get("d4_rco", ""))
    d4_o_sys = str(report.get("d4_rco_systemic", "") or "")
    d4_n = str(report.get("d4_rce", ""))
    d4_n_sys = str(report.get("d4_rce_systemic", "") or "")
    d4_o_human = bool(HUMAN_ERROR_RE.search(d4_o) and not d4_o_sys.strip()) or bool(HUMAN_ERROR_RE.search(d4_o_sys))
    d4_o_ok = bool(d4_o.strip()) and not d4_o_human and bool(report.get("d4_switch_on_off_verified"))
    _eval_col(
        "D4_O",
        d4_o_ok,
        100 if (d4_o_ok and report.get("d4_reverse_logic_passed")) else 30,
        "SQE-10" if d4_o_human else "SQE-12",
    )

    d4_n_human = bool(HUMAN_ERROR_RE.search(d4_n) and not d4_n_sys.strip()) or bool(HUMAN_ERROR_RE.search(d4_n_sys))
    cp_ref_ok = True
    if "d4_escape_cp_reference" in report and not str(report.get("d4_escape_cp_reference") or "").strip():
        cp_ref_ok = False
        extended_checks.append(
            {
                "check": "D4_ESCAPE_CONTROL_PLAN_REFERENCE",
                "status": "NOK",
                "detail": "Escape Point in D4 N lacks concrete Control Plan reference (`d4_escape_cp_reference`).",
            }
        )
    d4_n_ok = bool(d4_n.strip()) and d4_n.strip() != d4_o.strip() and not d4_n_human and cp_ref_ok
    _eval_col("D4_N", d4_n_ok, 95 if d4_n_ok else 15, "SQE-10" if d4_n_human else "SQE-11")

    d5_o = str(report.get("d5_pca_occurrence", ""))
    d5_n = str(report.get("d5_pca_escape", ""))
    has_poka = bool(report.get("d5_poka_yoke_level"))
    d5_training_only = bool(TRAINING_ONLY_RE.search(d5_o)) and not has_poka
    _eval_col(
        "D5_O",
        bool(d5_o.strip()) and not d5_training_only,
        100 if (not d5_training_only and report.get("d5_ppa_checked")) else 25,
        "SQE-14" if d5_training_only else "SQE-15",
    )
    d5_n_training_only = bool(TRAINING_ONLY_RE.search(d5_n)) and not has_poka
    _eval_col(
        "D5_N",
        bool(d5_n.strip()) and bool(report.get("d5_red_rabbit_defined")) and not d5_n_training_only,
        95 if (report.get("d5_red_rabbit_defined") and not d5_n_training_only) else 35,
        "SQE-14" if d5_n_training_only else "SQE-16",
    )

    d6_actions = report.get("d6_actions", []) or []
    has_proposed_in_d6 = bool(report.get("d6_has_proposed_only_actions", False)) or any(
        isinstance(a, dict) and str(a.get("status", "")).upper() == "PROPOSED" for a in d6_actions
    )
    if has_proposed_in_d6:
        extended_checks.append(
            {
                "check": "D6_PROPOSED_ACTION_LOCK",
                "status": "NOK",
                "detail": "Unimplemented `PROPOSED` action present in D6 — only `IMPLEMENTED` / `VERIFIED` actions qualify for D6 completion.",
            }
        )

    d6_o_ok = bool(report.get("d6_stats_verified")) and bool(report.get("d6_cut_in_id")) and not has_proposed_in_d6
    d6_n_ok = bool(report.get("d6_red_rabbit_verified")) and not bool(report.get("d6_premature_d3_exit")) and not has_proposed_in_d6
    _eval_col("D6_O", d6_o_ok, 100 if d6_o_ok else 30, "SQE-17")
    _eval_col("D6_N", d6_n_ok, 95 if d6_n_ok else 35, "SQE-18")

    fmea_rev_ok = True
    if "d7_fmea_revision" in report and not str(report.get("d7_fmea_revision") or "").strip():
        fmea_rev_ok = False
        extended_checks.append(
            {
                "check": "D7_FMEA_ID_AND_REVISION",
                "status": "NOK",
                "detail": "D7 lacks concrete PFMEA document ID / revision stamp (`d7_fmea_revision`).",
            }
        )
    read_across_ok = True
    if "d7_read_across_required" in report and bool(report.get("d7_read_across_required")) and not bool(report.get("d7_read_across_done")):
        read_across_ok = False
        extended_checks.append(
            {
                "check": "D7_HORIZONTAL_READ_ACROSS",
                "status": "NOK",
                "detail": "D7 horizontal Read-Across across sister lines/plants (`d7_read_across_done`) is incomplete.",
            }
        )

    d7_ok = bool(report.get("d7_pfmea_ap_updated")) and bool(report.get("d7_control_plan_2024_updated")) and fmea_rev_ok and read_across_ok
    _eval_col(
        "D7",
        d7_ok,
        100 if (d7_ok and report.get("d7_read_across_done")) else 45,
        "SQE-19" if not d7_ok else "SQE-20",
    )

    d8_ok = bool(report.get("d8_lessons_learned")) and bool(report.get("d8_management_signoff"))
    _eval_col("D8", d8_ok, 100 if d8_ok else 40, "SQE-21")

    overall_basic = "OK" if all(col_results[c]["basic"] == "OK" for c in columns) else "NOK"
    overall_exc = round(
        sum(col_results[c]["excellence_pct"] for c in columns) / len(columns),
        2,
    )

    rejection_draft = ""
    if overall_basic == "NOK":
        reasons = "; ".join(f"{t['id']} ({t['discipline']}): {t['trigger']}" for t in fired_triggers[:5])
        rejection_draft = (
            f"Subject: Clarification / Resubmission Request for 8D Report ({report.get('case_id', 'N/A')})\n"
            f"Overall Basic Gate: NOK | Excellence Score: {overall_exc}%\n"
            f"Required Evidence Gaps: {reasons}\n"
            "Please update the highlighted disciplines with objective verification evidence and resubmit."
        )

    return {
        "overall_basic": overall_basic,
        "overall_excellence_pct": overall_exc,
        "columns": col_results,
        "fired_sqe_triggers": fired_triggers,
        "extended_checks": extended_checks,
        "supplier_rejection_draft": rejection_draft,
        "requires_fresh_vda63_review": bool(report.get("is_critical_oem_report", False) or overall_basic == "NOK"),
    }

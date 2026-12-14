"""AIAG-VDA 2019 FMEA Action Priority (AP H/M/L), AIAG Control Plan 2024, and VDA 2 PPA 2026 helper.

Adapted from MIT-licensed concepts in RBraga01/Quality-Engineering-Skills.
Author: David Oertel
License: MIT
"""

from __future__ import annotations

from typing import Any

AUTHOR = "David Oertel"
LICENSE = "MIT"


def _validate_rank(name: str, val: int) -> int:
    ival = int(val)
    if not 1 <= ival <= 10:
        raise ValueError(f"{name} rank must be between 1 and 10 inclusive (got {val}).")
    return ival


def calculate_action_priority(severity: int, occurrence: int, detection: int) -> dict[str, Any]:
    """Compute AIAG-VDA FMEA 2019 Action Priority (H, M, or L). NEVER computes obsolete RPN."""
    s = _validate_rank("Severity", severity)
    o = _validate_rank("Occurrence", occurrence)
    d = _validate_rank("Detection", detection)

    # AIAG-VDA FMEA 2019 official Action Priority decision logic
    if s >= 9:
        if o >= 8:
            ap = "H"
        elif o >= 6:
            ap = "H" if d >= 2 else "M"
        elif o >= 4:
            ap = "H" if d >= 2 else "M"
        elif o >= 2:
            ap = "H" if d >= 5 else ("M" if d >= 2 else "L")
        else:
            ap = "L"
    elif s >= 7:
        if o >= 8:
            ap = "H"
        elif o >= 6:
            ap = "H" if d >= 2 else "M"
        elif o >= 4:
            ap = "H" if d >= 7 else ("M" if d >= 2 else "L")
        elif o >= 2:
            ap = "M" if d >= 5 else "L"
        else:
            ap = "L"
    elif s >= 5:
        if o >= 8:
            ap = "H" if d >= 5 else "M"
        elif o >= 6:
            ap = "H" if d >= 7 else ("M" if d >= 2 else "L")
        elif o >= 4:
            ap = "M" if d >= 5 else "L"
        else:
            ap = "L"
    elif s >= 2:
        if o >= 8:
            ap = "H" if d >= 7 else ("M" if d >= 5 else "L")
        elif o >= 6:
            ap = "M" if d >= 7 else "L"
        else:
            ap = "L"
    else:
        ap = "L"

    return {
        "severity": s,
        "occurrence": o,
        "detection": d,
        "action_priority": ap,
        "legacy_rpn_prohibited": True,
        "mandatory_action": ap == "H",
        "rationale": f"AIAG-VDA 2019 AP lookup (S={s}, O={o}, D={d}) -> {ap}",
    }


def check_control_plan_2024_readiness(entry: dict[str, Any]) -> dict[str, Any]:
    """Validate D7 Control Plan update against AIAG Control Plan 1st Ed. (2024) expectations."""
    missing: list[str] = []
    if not str(entry.get("poka_yoke_verification", "")).strip():
        missing.append("poka_yoke_verification (Poka-Yoke verification row)")
    if not str(entry.get("red_rabbit_frequency", "")).strip():
        missing.append("red_rabbit_frequency (Challenge-part test frequency per shift/setup)")
    if not str(entry.get("reaction_plan", "")).strip():
        missing.append("reaction_plan (Mandatory containment & escalation steps on NOK)")
    if not str(entry.get("safe_launch_plan", "")).strip():
        missing.append("safe_launch_plan (Temporary heightened containment post-PCA)")

    return {
        "ready": len(missing) == 0,
        "missing_elements": missing,
        "pass_through_characteristic": bool(entry.get("pass_through_characteristic", False)),
        "iec_82079_safe_warning_applied": bool(entry.get("safe_warning_applied", False)),
    }


def check_vda2_ppa_triggers(changes: dict[str, bool] | list[str]) -> dict[str, Any]:
    """Evaluate D5 changes against VDA Volume 2 PPA (7th Ed. 2026) / AIAG PPAP notification triggers."""
    trigger_catalog = {
        "design_change": "Design or drawing tolerance modification",
        "material_change": "Material specification, grade, or surface coating change",
        "tooling_or_cavity_change": "New, repaired, or transferred tooling / cavity",
        "process_parameter_change": "Process sequence, joining, heat-treat, or test method change",
        "sub_supplier_or_site_change": "Sub-supplier or manufacturing site relocation",
    }

    if isinstance(changes, list):
        active = [c for c in changes if c in trigger_catalog]
    else:
        active = [k for k, v in changes.items() if v and k in trigger_catalog]

    return {
        "ppa_ppap_notification_required": len(active) > 0,
        "triggered_criteria": [trigger_catalog[k] for k in active],
        "approval_status": "PENDING_HUMAN_REVIEW",
    }

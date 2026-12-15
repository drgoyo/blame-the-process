"""Deterministic RCA validator for 6M Ishikawa governance, Fishbone Y/N/? mapping, 3-legged 5-Why reverse logic,
verbal lab-test partner bridge, Escape Point Control Plan binding, and D4 15-minute Gemba co-creation.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

from typing import Any

AUTHOR = "drgoyo"
LICENSE = "MIT"

SIX_M_KEYS: tuple[str, ...] = (
    "Man",
    "Machine",
    "Method",
    "Material",
    "Measurement",
    "Milieu",
)

KT_DIMENSIONS: tuple[str, ...] = ("What", "Where", "When", "Extent")
VALID_D4_CAUSE_STATUSES = ("REVIEW", "VERIFIED", "CONFIRMED_BY_TEST", "REJECTED_BY_DATA")


def map_cause_to_fb_check(
    status: str,
    test_evidence_refs: list[str] | None = None,
    refuting_evidence_refs: list[str] | None = None,
) -> str:
    """Deterministic Fishbone check mapping:
    - `Y` strictly when `status == 'CONFIRMED_BY_TEST'` with at least one test evidence reference.
    - `N` strictly when `status == 'REJECTED_BY_DATA'` with at least one refuting evidence reference.
    - `?` in all other states (`VERIFIED` alone never maps to `Y`).
    """
    st = str(status or "REVIEW").strip().upper()
    if st == "CONFIRMED_BY_TEST" and test_evidence_refs and any(str(r).strip() for r in test_evidence_refs):
        return "Y"
    if st == "REJECTED_BY_DATA" and refuting_evidence_refs and any(str(r).strip() for r in refuting_evidence_refs):
        return "N"
    return "?"


def build_verbal_test_partner_bridge(
    cause_statement: str,
    verbal_summary: str,
    reported_by: str = "Lead Quality Engineer",
) -> dict[str, Any]:
    """Supportive Partner Bridge when a user verbally reports a shopfloor/lab test without an uploaded PDF yet."""
    return {
        "cause": str(cause_statement).strip(),
        "bridge_mode": "SUPPORTIVE_PARTNER_OPTIONS",
        "partner_message": (
            f"Got your shopfloor trial update ('{verbal_summary}'). To keep the audit trail solid without slowing you down, "
            "we can either (A) log your verbal test confirmation as a dated `INP-xxx` entry under "
            f"`{reported_by}` right now, or (B) stage the branch as `VERIFIED (?)` tagged `[Lab report pending]` until the file arrives."
        ),
        "options": [
            {
                "option_id": "LOG_VERBAL_INP_RECORD",
                "label": "Log verbal trial confirmation as INP-xxx (with date & test owner)",
                "resulting_status": "CONFIRMED_BY_TEST",
                "fb_check": "Y",
            },
            {
                "option_id": "STAGE_PENDING_LAB_REPORT",
                "label": "Stage as VERIFIED (?) with '[Lab report pending]' placeholder",
                "resulting_status": "VERIFIED",
                "fb_check": "?",
            },
        ],
    }


def validate_escape_point_cp_binding(escape_point: dict[str, Any] | None) -> dict[str, Any]:
    """Check whether D4 Escape / Non-Detection analysis binds to a concrete Control Plan reference (`cp_reference`)."""
    ep = escape_point if isinstance(escape_point, dict) else {}
    cp_ref = str(ep.get("cp_reference") or "").strip()
    station = str(ep.get("escape_station") or "").strip()
    method = str(ep.get("inspection_method") or "").strip()
    has_cp = bool(cp_ref and cp_ref.upper() not in {"[MISSING INPUT]", "[DATA MISSING]", "UNKNOWN", "TBD"})
    return {
        "cp_reference_bound": has_cp,
        "cp_reference": cp_ref if has_cp else "[MISSING INPUT]",
        "escape_station": station or "[MISSING INPUT]",
        "inspection_method": method or "[MISSING INPUT]",
        "partner_hint": (
            None
            if has_cp
            else "Add the exact Control Plan operation/characteristic ID (`cp_reference`) at the Escape Point so D4 N links cleanly to D7."
        ),
    }


def build_d4_cocreation_hypotheses(
    problem_statement: str,
    qe_gemba_clue: str,
    candidate_branches: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Supportive D4 Co-Creation: structure 2-3 contrasting hypotheses each paired with a 15-minute Gemba exclusion test."""
    raw_cands = list(candidate_branches or [])
    if not raw_cands:
        raw_cands = [
            {
                "branch": "Machine / Fixture",
                "hypothesis": f"Mechanical locating / clamping drift related to Gemba clue ({qe_gemba_clue or problem_statement})",
                "quick_15min_exclusion_test": "Compare 5 good vs. 5 NOK parts on fixture seating clearance using feeler gauge / dial indicator.",
            },
            {
                "branch": "Material / Lot",
                "hypothesis": "Incoming batch dimensional or hardness shift across suspect vs. non-suspect lots",
                "quick_15min_exclusion_test": "Cross-swap 10 parts from clean reference lot vs. suspect lot on the same station (BoB vs. WoW).",
            },
            {
                "branch": "Measurement / Detection",
                "hypothesis": "Inline sensor threshold or gauge repeatability allowing marginal parts to pass undetected",
                "quick_15min_exclusion_test": "Run 3 blind passes with a known-NOK Red-Rabbit part and check repeatability + reject interlock.",
            },
        ]
    structured = [
        {
            "hypothesis_id": f"HYP-{idx:02d}",
            "branch": str(c.get("branch", "Process")),
            "statement": f"{c.get('hypothesis', '')} [HYPOTHESIS]".strip(),
            "status": "REVIEW",
            "quick_15min_exclusion_test": str(c.get("quick_15min_exclusion_test", "Run 15-min shopfloor comparison trial.")),
        }
        for idx, c in enumerate(raw_cands[:3], start=1)
    ]
    return {
        "mode": "D4_CO_CREATION_OPEN_CAUSALITY",
        "qe_gemba_clue_anchored": str(qe_gemba_clue or "[MISSING INPUT]"),
        "hypotheses": structured,
        "excluded_path_rule": "Keep disproven hypotheses in case_kb_master.json as REJECTED_BY_DATA rather than deleting them.",
    }


def validate_6m_evidence_governance(ishikawa_6m: dict[str, list[Any]]) -> dict[str, Any]:
    """Assess evidence coverage across 6M branches and report low-coverage blindspots."""
    branch_status: dict[str, str] = {}
    low_or_empty: list[str] = []

    for branch in SIX_M_KEYS:
        entries = ishikawa_6m.get(branch, [])
        if not entries:
            branch_status[branch] = "NONE"
            low_or_empty.append(branch)
            continue
        levels = {
            str(e.get("evidence_coverage", "MEDIUM")).upper() if isinstance(e, dict) else "MEDIUM"
            for e in entries
        }
        if "HIGH" in levels:
            branch_status[branch] = "HIGH"
        elif "MEDIUM" in levels:
            branch_status[branch] = "MEDIUM"
        else:
            branch_status[branch] = "LOW"
            low_or_empty.append(branch)

    return {
        "branch_status": branch_status,
        "low_or_empty_branches": low_or_empty,
        "gap_alert": len(low_or_empty) >= 2,
    }


def run_5why_reverse_test(chain: list[str]) -> dict[str, Any]:
    """Run causal reverse-logic test ('Because Why N, therefore Why N-1') along a 5-Why chain."""
    cleaned = [str(item).strip() for item in chain if str(item).strip()]
    issues: list[str] = []
    if len(cleaned) < 3:
        issues.append(f"5-Why chain depth too shallow ({len(cleaned)} < 3 minimum levels).")

    reverse_statements: list[str] = []
    for idx in range(1, len(cleaned)):
        earlier = cleaned[idx - 1]
        deeper = cleaned[idx]
        if earlier.lower() == deeper.lower():
            issues.append(f"Circular step detected between level {idx} and {idx + 1}.")
        reverse_statements.append(f"Because '{deeper}', therefore '{earlier}'.")

    return {
        "depth": len(cleaned),
        "reverse_statements": reverse_statements,
        "issues": issues,
        "passed": len(issues) == 0,
    }


def validate_kt_is_is_not(kt_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify Kepner-Tregoe IS / IS-NOT table captures Distinctions and Changes."""
    seen_dims: set[str] = set()
    issues: list[str] = []

    for row in kt_rows:
        dim = str(row.get("dimension", "")).strip()
        seen_dims.add(dim)
        for field in ("is_text", "is_not_text", "distinction", "change"):
            if not str(row.get(field, "")).strip():
                issues.append(f"KT dimension '{dim}' missing '{field}'.")

    missing_dims = [d for d in KT_DIMENSIONS if d not in seen_dims]
    if missing_dims:
        issues.append(f"Missing required KT dimensions: {', '.join(missing_dims)}.")

    return {
        "passed": len(issues) == 0,
        "issues": issues,
    }


def validate_rca_package(
    ishikawa_6m: dict[str, list[Any]],
    rco_chain: list[str],
    rce_chain: list[str],
    kt_rows: list[dict[str, Any]] | None = None,
    escape_point: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run holistic RCA validation combining 6M governance, separated RCO/RCE 5-Why, optional KT, and CP binding."""
    six_m = validate_6m_evidence_governance(ishikawa_6m)
    rco = run_5why_reverse_test(rco_chain)
    rce = run_5why_reverse_test(rce_chain)
    issues: list[str] = []

    if rco_chain == rce_chain and len(rco_chain) > 0:
        issues.append("Occurrence (RCO) and Non-Detection/Escape (RCE) 5-Why chains must be distinct.")
    if not rco["passed"]:
        issues.extend([f"RCO: {i}" for i in rco["issues"]])
    if not rce["passed"]:
        issues.extend([f"RCE: {i}" for i in rce["issues"]])

    kt_result = None
    if kt_rows is not None:
        kt_result = validate_kt_is_is_not(kt_rows)
        if not kt_result["passed"]:
            issues.extend(kt_result["issues"])

    cp_binding = validate_escape_point_cp_binding(escape_point) if escape_point is not None else None

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "six_m_governance": six_m,
        "rco_reverse_test": rco,
        "rce_reverse_test": rce,
        "kt_validation": kt_result,
        "escape_point_cp_binding": cp_binding,
    }

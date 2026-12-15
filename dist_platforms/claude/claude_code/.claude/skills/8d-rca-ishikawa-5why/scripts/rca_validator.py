"""Deterministic RCA validator for 6M Ishikawa evidence governance, 3-legged 5-Why reverse logic, and KT IS/IS-NOT.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

from typing import Any

AUTHOR = "David Oertel"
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
            str(e.get("evidence_coverage", "MEDIUM")).upper()
            if isinstance(e, dict)
            else "MEDIUM"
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
) -> dict[str, Any]:
    """Run holistic RCA validation combining 6M governance, separated RCO/RCE 5-Why, and optional KT."""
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

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "six_m_governance": six_m,
        "rco_reverse_test": rco,
        "rce_reverse_test": rce,
        "kt_validation": kt_result,
    }

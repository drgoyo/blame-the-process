"""Deterministic initial escalation & precautionary hold engine for 8D cases.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from case_kb_manager import DEFAULT_BRIEFING_PATH, DEFAULT_MASTER_PATH, save_master

AUTHOR = "David Oertel"
LICENSE = "MIT"

TIER_ORDER: dict[str, int] = {
    "L0_GREEN": 0,
    "L1_YELLOW": 1,
    "L2_ORANGE": 2,
    "L3_RED": 3,
}

UNKNOWN_SENTINELS = {
    "",
    "unknown",
    "tbd",
    "n/a",
    "missing data",
    "data missing",
    "missing",
    "unclear",
}


def _default_rules_path() -> Path:
    base = Path(__file__).resolve().parent.parent
    local_candidate = base / "references" / "escalation_rules.yaml"
    if local_candidate.exists():
        return local_candidate
    shared_candidate = base.parent.parent / "references" / "escalation_rules.yaml"
    if shared_candidate.exists():
        return shared_candidate
    raise FileNotFoundError("Cannot locate references/escalation_rules.yaml")


def load_rules(rules_path: Path | str | None = None) -> dict[str, Any]:
    """Load configurable escalation_rules.yaml."""
    p = Path(rules_path) if rules_path is not None else _default_rules_path()
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def _is_unknown(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        norm = val.strip().lower().strip("[]").replace("_", " ").replace("-", " ")
        norm = " ".join(norm.split())
        if norm in UNKNOWN_SENTINELS:
            return True
    return False


def _coerce_opt_bool(val: Any) -> bool | None:
    if _is_unknown(val):
        return None
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in {"true", "yes", "y", "1"}:
            return True
        if norm in {"false", "no", "n", "0"}:
            return False
    return None


def _max_tier(tier_a: str, tier_b: str) -> str:
    return tier_a if TIER_ORDER.get(tier_a, 0) >= TIER_ORDER.get(tier_b, 0) else tier_b


def evaluate_escalation(
    master: dict[str, Any],
    inputs: dict[str, Any] | None = None,
    pass_id: str = "PASS_D0",
    rules_path: Path | str | None = None,
) -> dict[str, Any]:
    """Evaluate severity, scope, hard overrides, precautionary hold, and tier drift."""
    rules = load_rules(rules_path)
    data = inputs if inputs is not None else master

    safety_risk = _coerce_opt_bool(data.get("safety_regulatory_risk"))
    field_exposure = _coerce_opt_bool(data.get("field_exposure"))
    multi_oem = _coerce_opt_bool(data.get("multi_oem_impact"))
    clean_point = _coerce_opt_bool(data.get("clean_point"))
    transit_exposure = bool(_coerce_opt_bool(data.get("transit_exposure")) or False)
    oem_warehouse = bool(_coerce_opt_bool(data.get("oem_warehouse_exposure")) or False)
    line_stop = bool(_coerce_opt_bool(data.get("line_stop_risk")) or False)
    repeat_defect = bool(_coerce_opt_bool(data.get("repeat_defect")) or False)
    oem_prog = bool(_coerce_opt_bool(data.get("oem_escalation_program")) or False)
    people_risk_high = bool(_coerce_opt_bool(data.get("people_risk_high")) or False)
    unallocated_qty = int(data.get("unallocated_qty", 0) or 0)
    sorting_scrap_pct = float(data.get("sorting_scrap_pct", 0.0) or 0.0)
    fmea_sev = int(data.get("fmea_severity", 0) or 0)
    ev_ids = list(data.get("evidence_ids", []))

    # Determine severity level
    if safety_risk is True or people_risk_high or fmea_sev >= 9:
        severity = "SEV-4"
    elif fmea_sev == 8 or repeat_defect or oem_prog or bool(_coerce_opt_bool(data.get("functional_loss"))):
        severity = "SEV-3"
    elif fmea_sev >= 5 or bool(_coerce_opt_bool(data.get("performance_degradation"))):
        severity = "SEV-2"
    else:
        severity = "SEV-1"

    # Determine scope level
    if field_exposure is True or multi_oem is True:
        scope = "SCOPE-4"
    elif (
        transit_exposure
        or line_stop
        or unallocated_qty > 0
        or sorting_scrap_pct >= 5.0
        or clean_point is False
    ):
        scope = "SCOPE-3"
    elif oem_warehouse or bool(_coerce_opt_bool(data.get("multi_lot"))):
        scope = "SCOPE-2"
    else:
        scope = "SCOPE-1"

    tier = rules["matrix_default"][severity][scope]
    fired_rules: list[dict[str, Any]] = [
        {
            "rule_id": "MATRIX_DEFAULT",
            "reason": f"Base matrix lookup {severity} x {scope} -> {tier}",
            "evidence_ids": ev_ids,
        }
    ]

    # Evaluate hard overrides
    if safety_risk is True and (field_exposure is True or multi_oem is True):
        tier = _max_tier(tier, "L3_RED")
        fired_rules.append(
            {
                "rule_id": "OVR-01_SAFETY_OR_REGULATORY_FIELD_OR_MULTI_OEM",
                "reason": "Safety/regulatory impact with field exposure or multi-OEM spillover (VDA PSCR).",
                "evidence_ids": ev_ids,
            }
        )
    elif safety_risk is True:
        tier = _max_tier(tier, "L2_ORANGE")
        fired_rules.append(
            {
                "rule_id": "OVR-02_SAFETY_OR_REGULATORY_ANY",
                "reason": "Safety/regulatory impact requires minimum L2_ORANGE and PSCR review.",
                "evidence_ids": ev_ids,
            }
        )

    if line_stop or (transit_exposure and (unallocated_qty > 0 or sorting_scrap_pct >= 5.0)):
        tier = _max_tier(tier, "L2_ORANGE")
        fired_rules.append(
            {
                "rule_id": "OVR-03_LINE_STOP_OR_HIGH_TRANSIT_SCRAP",
                "reason": "Line-stop risk, unallocated transit balance, or sorting scrap >= 5%.",
                "evidence_ids": ev_ids,
            }
        )

    if repeat_defect or oem_prog:
        tier = _max_tier(tier, "L2_ORANGE")
        fired_rules.append(
            {
                "rule_id": "OVR-04_REPEAT_DEFECT_OR_OEM_ESCALATION",
                "reason": "Repeat defect or active OEM escalation program.",
                "evidence_ids": ev_ids,
            }
        )

    # Precautionary hold rule for missing critical inputs
    critical_fields = rules.get(
        "precautionary_rules", {}
    ).get(
        "critical_fields",
        ["safety_regulatory_risk", "field_exposure", "multi_oem_impact", "clean_point"],
    )
    coerced_map = {
        "safety_regulatory_risk": safety_risk,
        "field_exposure": field_exposure,
        "multi_oem_impact": multi_oem,
        "clean_point": clean_point,
    }
    missing_critical = [
        f
        for f in critical_fields
        if (coerced_map[f] is None if f in coerced_map else _is_unknown(data.get(f)))
    ]
    precautionary_hold = len(missing_critical) > 0

    if precautionary_hold:
        if safety_risk is None:
            min_tier = rules.get("precautionary_rules", {}).get("min_tier_if_safety_unknown", "L2_ORANGE")
            tier = _max_tier(tier, min_tier)
            fired_rules.append(
                {
                    "rule_id": "PRECAUTIONARY_SAFETY_UNKNOWN",
                    "reason": "Safety/regulatory relevance unknown; blocking L0_GREEN/L1_YELLOW clearance.",
                    "evidence_ids": ev_ids,
                }
            )
        else:
            min_tier = rules.get("precautionary_rules", {}).get("min_tier_if_any_missing", "L1_YELLOW")
            tier = _max_tier(tier, min_tier)
            fired_rules.append(
                {
                    "rule_id": "PRECAUTIONARY_HOLD_MISSING_INPUTS",
                    "reason": f"Missing critical escalation inputs ({', '.join(missing_critical)}); blocking L0_GREEN.",
                    "evidence_ids": ev_ids,
                }
            )

    prev = master.get("current_escalation")
    if prev and prev.get("escalation_tier"):
        drift = (
            f"{prev.get('pass_id', 'PREV')}: {prev['escalation_tier']} -> {pass_id}: {tier}"
        )
    else:
        drift = f"{pass_id}: {tier} (initial)"

    tier_cfg = rules["tiers"][tier]
    case_id = master.get("case_id", data.get("case_id", "UNKNOWN"))
    hold_note = " | PRECAUTIONARY HOLD" if precautionary_hold else ""
    mgmt_draft = (
        f"[HUMAN_CONFIRMATION_REQUIRED] {case_id} ({pass_id}): Tier {tier}{hold_note}\n"
        f"- Matrix: {severity} x {scope} | SLA: {tier_cfg['required_sla']}\n"
        f"- Evidence IDs: {', '.join(ev_ids) if ev_ids else 'None registered yet'}\n"
        f"- Notify Plant Ops: {', '.join(tier_cfg['notify_roles']['plant_ops']) or 'None'}\n"
        f"- Notify Corporate/PSCR: {', '.join(tier_cfg['notify_roles']['corporate_quality_pscr']) or 'None'}"
    )

    return {
        "pass_id": pass_id,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "severity_level": severity,
        "scope_level": scope,
        "escalation_tier": tier,
        "precautionary_hold": precautionary_hold,
        "missing_critical_inputs": missing_critical,
        "fired_rules": fired_rules,
        "notify_roles": tier_cfg["notify_roles"],
        "required_sla": tier_cfg["required_sla"],
        "recommended_next_skills_and_subagents": tier_cfg["recommended_next"],
        "escalation_drift": drift,
        "human_confirmation_required": True,
        "management_draft": mgmt_draft,
    }


def persist_escalation_and_briefing(
    master: dict[str, Any],
    result: dict[str, Any],
    master_path: Path | str = DEFAULT_MASTER_PATH,
    briefing_path: Path | str | None = DEFAULT_BRIEFING_PATH,
) -> Path:
    """Persist escalation evaluation result into case_kb_master.json and refresh briefing."""
    history = master.setdefault("escalation_history", [])
    history.append(result)
    master["current_escalation"] = result
    return save_master(master, master_path=master_path, briefing_path=briefing_path)

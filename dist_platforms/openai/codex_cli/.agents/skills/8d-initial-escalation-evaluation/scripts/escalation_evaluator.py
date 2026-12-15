#!/usr/bin/env python3
"""Deterministic 4-Level Automotive Complaint Escalation Evaluator (`8d-initial-escalation-evaluation`).

Implements the generic 4-step automotive escalation matrix (`Level 0..4`):
1. Customer-Side Evaluation: `Severity = max(Customer Perception 1..4, Effect of Failure 1..4)`.
2. Manufacturing Plant Quality Evaluation: `A - Internal Occurrence (1..3)` x `B - Internal Detection (1..3)` -> `A & B (1..3)`.
3. End-Rating Matrix: `A & B (1..3)` x `Severity (1..4)` -> `Escalation Level (0..4)`.
4. Functional Information Matrix (`Level 0..4`), `Product Safety & Conformity Representative (PSCR)` trigger,
   and automatic 9-field English escalation email draft whenever `escalation_level >= 3` or
   `provisional_level_max >= 3` (with mandatory `SEND EMAIL WITHOUT ATTACHMENTS` at `Level 4`).
5. Zero guessing on missing D0 inputs: returns `PROVISIONAL_MISSING_INPUTS` with exact mathematical corridor
   `provisional_level_min..provisional_level_max` and `HUMAN_CONFIRMATION_REQUIRED`.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

AUTHOR = "drgoyo"
LICENSE = "MIT"
MISSING_MARKER = "[MISSING INPUT]"

LEVEL_TO_LEGACY_TIER: dict[int, str] = {
    0: "L0_GREEN",
    1: "L1_YELLOW",
    2: "L2_ORANGE",
    3: "L2_ORANGE",
    4: "L3_RED",
}

CLARIFYING_QUESTIONS: dict[str, str] = {
    "customer_perception": "How severe is the customer's reaction (Customer Perception 1=minor inquiry .. 4=formal customer escalation program opened)?",
    "effect_of_failure": "What is the operational impact at the customer (Effect of Failure 1=sporadic/no field risk .. 4=critical safety/accident/contract risk)?",
    "occurrence_a": "How does Manufacturing Plant Quality rate A - Internal Occurrence (1=prevented by Poka-Yoke, 2=sporadic variation, 3=can recur anytime)?",
    "detection_b": "How does Manufacturing Plant Quality rate B - Internal Detection (1=guaranteed automated detection, 2=moderate escape risk, 3=no internal detection)?",
    "product_safety_or_liability_relevant": "Is the complaint relevant to product safety, regulatory compliance, or product liability (PSCR involvement, yes/no)?",
}


def _default_rules_path() -> Path:
    base = Path(__file__).resolve().parent.parent
    for cand in (
        base / "references" / "escalation_rules.yaml",
        base.parent.parent / "references" / "escalation_rules.yaml",
    ):
        if cand.is_file():
            return cand
    raise FileNotFoundError("Cannot locate references/escalation_rules.yaml")


def load_rules(rules_path: Path | str | None = None) -> dict[str, Any]:
    p = Path(rules_path) if rules_path is not None else _default_rules_path()
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def _is_unknown(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        norm = val.strip().lower().strip("[]").replace("_", " ").replace("-", " ")
        norm = " ".join(norm.split())
        if norm in {"", "unknown", "tbd", "n/a", "missing", "missing input", "data missing", "missing data", "unclear", "none", "open"}:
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
    raise ValueError(f"Invalid boolean flag value: {val!r}")


def _parse_scale_int(val: Any, field_name: str, valid_values: tuple[int, ...]) -> int | None:
    if _is_unknown(val):
        return None
    if isinstance(val, bool):
        raise ValueError(f"{field_name} must be an integer in {valid_values} or None, got bool {val!r}")
    try:
        iv = int(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer in {valid_values} or None, got {val!r}") from exc
    if iv not in valid_values:
        raise ValueError(f"{field_name}={iv} outside valid scale {valid_values}")
    return iv


def _clean_field(val: Any) -> str:
    if _is_unknown(val):
        return MISSING_MARKER
    if isinstance(val, bool):
        return "yes" if val else "no"
    return str(val).strip()


def _map_legacy_inputs_if_needed(data: dict[str, Any]) -> dict[str, Any]:
    """Support legacy boolean D0/D2/D3 dicts when explicit 1..4 / 1..3 matrix scales are omitted."""
    has_matrix_keys = any(
        k in data for k in ("customer_perception", "effect_of_failure", "severity", "occurrence_a", "detection_b")
    )
    if has_matrix_keys:
        return dict(data)

    mapped = dict(data)
    safety = _coerce_opt_bool(data.get("safety_regulatory_risk"))
    field_exp = _coerce_opt_bool(data.get("field_exposure"))
    multi_oem = _coerce_opt_bool(data.get("multi_oem_impact"))
    clean_pt = _coerce_opt_bool(data.get("clean_point"))
    line_stop = bool(_coerce_opt_bool(data.get("line_stop_risk")) or False)
    transit = bool(_coerce_opt_bool(data.get("transit_exposure")) or False)
    oem_wh = bool(_coerce_opt_bool(data.get("oem_warehouse_exposure")) or False)
    repeat_def = bool(_coerce_opt_bool(data.get("repeat_defect")) or False)
    oem_prog = bool(_coerce_opt_bool(data.get("oem_escalation_program")) or False)
    unalloc = int(data.get("unallocated_qty", 0) or 0)
    scrap_pct = float(data.get("sorting_scrap_pct", 0.0) or 0.0)
    fmea_sev = int(data.get("fmea_severity", 0) or 0)

    if "product_safety_or_liability_relevant" not in mapped:
        mapped["product_safety_or_liability_relevant"] = safety

    if any(x is None for x in (safety, field_exp, multi_oem, clean_pt)):
        # Keep missing scales None so PROVISIONAL_MISSING_INPUTS & precautionary_hold fire deterministically
        if safety is True or fmea_sev >= 9:
            mapped["effect_of_failure"] = 4
            mapped["customer_perception"] = 4 if (field_exp is True or multi_oem is True) else 3
        elif line_stop or repeat_def or oem_prog or fmea_sev == 8:
            mapped["effect_of_failure"] = 3
            mapped["customer_perception"] = 3
        else:
            mapped["customer_perception"] = 2 if (oem_wh or transit) else None
            mapped["effect_of_failure"] = 2 if (fmea_sev >= 5 or transit) else None
        mapped["occurrence_a"] = None
        mapped["detection_b"] = None
        return mapped

    # All 4 legacy critical booleans explicitly known
    if safety is True and (field_exp is True or multi_oem is True):
        mapped.update({"customer_perception": 4, "effect_of_failure": 4, "occurrence_a": 3, "detection_b": 3})
    elif safety is True or line_stop or repeat_def or oem_prog or (transit and (unalloc > 0 or scrap_pct >= 5.0)) or clean_pt is False and (transit or unalloc > 0):
        mapped.update({"customer_perception": 3, "effect_of_failure": 3, "occurrence_a": 2, "detection_b": 2})
    elif oem_wh or clean_pt is False or fmea_sev >= 5:
        mapped.update({"customer_perception": 2, "effect_of_failure": 2, "occurrence_a": 1, "detection_b": 2})
    else:
        mapped.update({"customer_perception": 1, "effect_of_failure": 1, "occurrence_a": 1, "detection_b": 1})
    return mapped


def _build_email_draft(
    *,
    rules: dict[str, Any],
    case: dict[str, Any],
    inputs: dict[str, Any],
    effective_level: int,
    escalation_level: int | None,
    provisional_min: int,
    provisional_max: int,
    pscr_required: bool | None,
    pscr_status: str,
) -> dict[str, Any]:
    info_cfg = rules["information_matrix"][effective_level]
    attachments_allowed = bool(info_cfg["attachments_allowed"])
    attachment_warning = "SEND EMAIL WITHOUT ATTACHMENTS" if not attachments_allowed else None

    to_roles = list(info_cfg.get("to_roles", []))
    pscr_role = "Product Safety & Conformity Representative (PSCR)"
    if pscr_required is True and pscr_role not in to_roles:
        to_roles.append(pscr_role)
    elif pscr_status == "UNSPECIFIED_CHECK_REQUIRED" and f"{pscr_role} (verify safety/liability)" not in to_roles:
        to_roles.append(f"{pscr_role} (verify safety/liability)")
    cc_optional_roles = list(info_cfg.get("cc_optional_roles", []))

    email_inputs = inputs.get("email_fields") if isinstance(inputs.get("email_fields"), dict) else {}

    def _pick(*keys: str) -> str:
        for k in keys:
            if k in email_inputs and not _is_unknown(email_inputs[k]):
                return _clean_field(email_inputs[k])
            if k in inputs and not _is_unknown(inputs[k]):
                return _clean_field(inputs[k])
            if k in case and not _is_unknown(case[k]):
                return _clean_field(case[k])
        return MISSING_MARKER

    other_cust = _pick("other_customers_affected", "multi_oem_impact")
    total_qty = _pick("affected_total_quantity", "suspect_qty")
    if other_cust.lower() in {"no", "false"} and total_qty == MISSING_MARKER:
        multi_summary = "No other customers affected"
    elif other_cust != MISSING_MARKER or total_qty != MISSING_MARKER:
        multi_summary = f"Other customers: {other_cust} | Total suspect qty: {total_qty}"
    else:
        multi_summary = MISSING_MARKER

    ordered_fields: dict[str, str] = {
        "affected_customer": _pick("affected_customer", "customer"),
        "part_name_and_number": _pick("part_name_and_number", "part_number"),
        "failure_description": _pick("failure_description", "problem_description", "title"),
        "failure_effect": _pick("failure_effect"),
        "function_and_safety_relevance": _pick("function_and_safety_relevance", "function_relevant", "product_safety_or_liability_relevant"),
        "customer_statement_severity": _pick("customer_statement_severity", "customer_statement"),
        "internal_quality_statement": _pick("internal_quality_statement"),
        "affected_amount_at_customer": _pick("affected_amount_at_customer", "affected_parts_at_customer"),
        "multi_customer_and_total_quantity": multi_summary,
    }

    case_id = str(case.get("case_id") or MISSING_MARKER)
    title = str(case.get("title") or MISSING_MARKER)
    level_tag = (
        f"Level {escalation_level}"
        if escalation_level is not None
        else f"PROVISIONAL Level {provisional_min}..{provisional_max} (conservative Level {effective_level})"
    )
    no_att_tag = " [SEND EMAIL WITHOUT ATTACHMENTS]" if not attachments_allowed else ""
    subject = f"[DRAFT] Quality Escalation {level_tag}{no_att_tag} — {case_id} ({ordered_fields['affected_customer']} / {title})"

    lines: list[str] = [
        f"### Escalation Email Draft (`{info_cfg['information_requirements']}` — `HUMAN_CONFIRMATION_REQUIRED`)",
    ]
    if attachment_warning:
        lines.append(f"> **MANDATORY LEVEL-4 RULE: {attachment_warning}**")
    lines.extend(
        [
            f"- **Subject:** {subject}",
            f"- **To (Functional Roles):** {', '.join(to_roles)}",
            f"- **CC / Optional:** {', '.join(cc_optional_roles) if cc_optional_roles else 'None'}",
            f"- **Attachments allowed:** `{'true' if attachments_allowed else 'false'}`",
            "",
            "**Mandatory 9-Field Escalation Summary:**",
        ]
    )
    for fdef in rules["email_template_fields"]:
        fkey = fdef["key"]
        lines.append(f"- **{fdef['label_en']}:** {ordered_fields[fkey]}")

    return {
        "subject": subject,
        "to_roles": to_roles,
        "cc_optional_roles": cc_optional_roles,
        "attachments_allowed": attachments_allowed,
        "attachment_warning": attachment_warning,
        "fields": ordered_fields,
        "body_markdown": "\n".join(lines),
        "approval_status": "HUMAN_CONFIRMATION_REQUIRED",
        "autonomous_send_allowed": False,
    }


def render_escalation_markdown(result: dict[str, Any]) -> str:
    """Render clean English Markdown covering Rating Table, Information Matrix, and 9-Field Email Draft."""
    cp = result["customer_perception"] if result["customer_perception"] is not None else MISSING_MARKER
    ef = result["effect_of_failure"] if result["effect_of_failure"] is not None else MISSING_MARKER
    sev = result["severity"] if result["severity"] is not None else f"{MISSING_MARKER} (corridor)"
    occ = result["occurrence_a"] if result["occurrence_a"] is not None else MISSING_MARKER
    det = result["detection_b"] if result["detection_b"] is not None else MISSING_MARKER
    ab = result["ab_rating"] if result["ab_rating"] is not None else MISSING_MARKER
    lvl_disp = result["escalation_level_label"]

    md_lines = [
        f"### 4-Level Complaint Escalation Evaluation (`{result['pass_name']}`)",
        "| Dimension | Rating | Operational Criterion |",
        "|---|---|---|",
        f"| **Customer Perception** (`1..4`) | `{cp}` | {result['customer_perception_criteria']} |",
        f"| **Effect of Failure** (`1..4`) | `{ef}` | {result['effect_of_failure_criteria']} |",
        f"| **Severity** (`max`) | **`{sev}`** | Highest customer-side rating governs |",
        f"| **A - Internal Occurrence** (`1..3`) | `{occ}` | {result['occurrence_a_criteria']} |",
        f"| **B - Internal Detection** (`1..3`) | `{det}` | {result['detection_b_criteria']} |",
        f"| **A & B (Plant Quality)** (`1..3`) | **`{ab}`** | Matrix `B - Detection x A - Occurrence` |",
        f"| **Escalation Level** (`0..4`) | **`{lvl_disp}`** | Status: `{result['evaluation_status']}` (Drift: `{result['level_drift']}`) |",
        "",
        f"### Functional Information Matrix (`Level {result['effective_matrix_level']}`)",
        f"- **Target Functions:** {result['target_functions']}",
        f"- **Cumulative Functions:** {result['target_functions_cumulative']}",
        f"- **Communication Channel:** {result['communication_channel']}",
        f"- **Information Requirements:** `{result['information_requirements']}`",
        f"- **PSCR Status:** `{result['pscr_status']}` (`pscr_required={result['pscr_required']}`)",
    ]
    if result.get("recommended_next_skills"):
        md_lines.append(f"- **Recommended Next Skills:** {', '.join(result['recommended_next_skills'])}")
    if result.get("email_draft"):
        md_lines.append("")
        md_lines.append(result["email_draft"]["body_markdown"])
    return "\n".join(md_lines)


def evaluate_escalation(
    case: dict[str, Any],
    inputs: dict[str, Any] | None = None,
    pass_id: str | None = None,
    *,
    pass_name: str = "PASS_D0",
    rules_path: Path | str | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Deterministically evaluate 4-Level Complaint Escalation (`Level 0..4`) and Functional Information Matrix."""
    del language  # Public repo outputs strictly 100% English
    eff_pass = str(pass_id or pass_name or "PASS_D0")
    rules = load_rules(rules_path)
    raw_in = inputs if inputs is not None else case
    norm_in = _map_legacy_inputs_if_needed(raw_in)

    ev_ids = list(
        norm_in.get("evidence_ids")
        or [e.get("ev_id") for e in case.get("evidence", []) if isinstance(e, dict) and e.get("ev_id")]
    )

    cp = _parse_scale_int(norm_in.get("customer_perception"), "customer_perception", (1, 2, 3, 4))
    ef = _parse_scale_int(norm_in.get("effect_of_failure"), "effect_of_failure", (1, 2, 3, 4))
    explicit_sev = _parse_scale_int(norm_in.get("severity"), "severity", (1, 2, 3, 4))
    occ_a = _parse_scale_int(norm_in.get("occurrence_a"), "occurrence_a", (1, 2, 3))
    det_b = _parse_scale_int(norm_in.get("detection_b"), "detection_b", (1, 2, 3))

    raw_pscr = (
        norm_in.get("product_safety_or_liability_relevant")
        if norm_in.get("product_safety_or_liability_relevant") is not None
        else (
            norm_in.get("pscr_safety_flag")
            if norm_in.get("pscr_safety_flag") is not None
            else norm_in.get("safety_regulatory_risk")
        )
    )
    pscr_bool = _coerce_opt_bool(raw_pscr)
    if pscr_bool is None:
        pscr_required: bool | None = None
        pscr_status = "UNSPECIFIED_CHECK_REQUIRED"
    elif pscr_bool is True:
        pscr_required = True
        pscr_status = "PSCR_REQUIRED"
    else:
        pscr_required = False
        pscr_status = "NOT_APPLICABLE_CONFIRMED_NO"

    missing_inputs: list[str] = []
    if cp is not None and ef is not None:
        calculated_sev = max(cp, ef)
        if explicit_sev is not None and explicit_sev != calculated_sev:
            raise ValueError(
                f"Explicit severity={explicit_sev} contradicts max(customer_perception={cp}, effect_of_failure={ef})={calculated_sev}"
            )
        severity: int | None = calculated_sev
        sev_candidates = [calculated_sev]
    elif explicit_sev is not None:
        if cp is not None and cp > explicit_sev:
            raise ValueError(f"customer_perception={cp} cannot exceed explicit severity={explicit_sev}")
        if ef is not None and ef > explicit_sev:
            raise ValueError(f"effect_of_failure={ef} cannot exceed explicit severity={explicit_sev}")
        severity = explicit_sev
        sev_candidates = [explicit_sev]
    else:
        if cp is None:
            missing_inputs.append("customer_perception")
        if ef is None:
            missing_inputs.append("effect_of_failure")
        cp_cands = [cp] if cp is not None else [1, 2, 3, 4]
        ef_cands = [ef] if ef is not None else [1, 2, 3, 4]
        sev_candidates = sorted({max(c, e) for c in cp_cands for e in ef_cands})
        severity = sev_candidates[0] if len(sev_candidates) == 1 else None

    if occ_a is None:
        missing_inputs.append("occurrence_a")
    if det_b is None:
        missing_inputs.append("detection_b")

    # Track legacy missing critical fields if legacy caller passed them
    legacy_missing = [
        k
        for k in ("safety_regulatory_risk", "field_exposure", "multi_oem_impact", "clean_point")
        if k in raw_in and _is_unknown(raw_in.get(k))
    ]

    matrix_ab = rules["matrix_ab"]
    if occ_a is not None and det_b is not None:
        ab_rating: int | None = int(matrix_ab[det_b][occ_a])
        ab_candidates = [ab_rating]
    else:
        a_cands = [occ_a] if occ_a is not None else [1, 2, 3]
        b_cands = [det_b] if det_b is not None else [1, 2, 3]
        ab_candidates = sorted({int(matrix_ab[b][a]) for a in a_cands for b in b_cands})
        ab_rating = None

    matrix_end = rules["matrix_end_rating"]
    possible_levels = sorted({int(matrix_end[ab][s]) for ab in ab_candidates for s in sev_candidates})
    provisional_level_min = min(possible_levels)
    provisional_level_max = max(possible_levels)

    if not missing_inputs and not legacy_missing:
        evaluation_status = "CONFIRMED_COMPLETE"
        escalation_level: int | None = possible_levels[0]
        effective_level = escalation_level
        escalation_level_label = f"Level {escalation_level}"
    else:
        evaluation_status = "PROVISIONAL_MISSING_INPUTS"
        escalation_level = None
        effective_level = max(1, provisional_level_max)
        escalation_level_label = f"PROVISIONAL (Level {provisional_level_min}..Level {provisional_level_max})"

    info_cfg = rules["information_matrix"][effective_level]
    target_functions = str(info_cfg["target_functions"])
    target_functions_cumulative = str(info_cfg["target_functions_cumulative"])
    comm_base = str(info_cfg["communication_channel"])
    if pscr_required is True:
        communication_channel = f"{comm_base} [+ Product Safety & Conformity Representative (PSCR) mandatory]"
    elif pscr_status == "UNSPECIFIED_CHECK_REQUIRED":
        communication_channel = f"{comm_base} [PSCR product-safety/liability check required]"
    else:
        communication_channel = comm_base

    information_requirements = str(info_cfg["information_requirements"])
    attachments_allowed = bool(info_cfg["attachments_allowed"])

    recommended_next_skills = ["8d-case-core"]
    if effective_level >= 2:
        recommended_next_skills.extend(["8d-customer-wording-and-audit-shield", "8d-vda-aiag-excel-suite"])
    if pscr_required is True or pscr_status == "UNSPECIFIED_CHECK_REQUIRED" or effective_level >= 3:
        recommended_next_skills.append("automotive-risk-assessment-v3")

    email_draft_required = bool(
        (escalation_level is not None and escalation_level >= 3) or provisional_level_max >= 3
    )
    force_email_draft = bool(norm_in.get("force_email_draft", False))
    email_draft = (
        _build_email_draft(
            rules=rules,
            case=case,
            inputs=norm_in,
            effective_level=effective_level,
            escalation_level=escalation_level,
            provisional_min=provisional_level_min,
            provisional_max=provisional_level_max,
            pscr_required=pscr_required,
            pscr_status=pscr_status,
        )
        if (email_draft_required or force_email_draft)
        else None
    )

    history = case.setdefault("escalation_history", [])
    curr_disp = (
        f"Level {escalation_level}"
        if escalation_level is not None
        else f"PROVISIONAL Level {provisional_level_min}..{provisional_level_max}"
    )
    prev = case.get("current_escalation") or (history[-1] if history else None)
    if isinstance(prev, dict) and prev.get("effective_matrix_level") is not None:
        prev_pass = prev.get("pass_name") or prev.get("pass_id") or "PREV"
        prev_eff = int(prev.get("effective_matrix_level", 0))
        prev_disp = (
            f"Level {prev['escalation_level']}"
            if prev.get("escalation_level") is not None
            else f"PROVISIONAL Level {prev.get('provisional_level_min')}..{prev.get('provisional_level_max')}"
        )
        if effective_level > prev_eff:
            level_drift = f"UPGRADE: {prev_pass}: {prev_disp} -> {eff_pass}: {curr_disp}"
        elif effective_level < prev_eff:
            level_drift = f"DOWNGRADE: {prev_pass}: {prev_disp} -> {eff_pass}: {curr_disp}"
        elif prev.get("evaluation_status") != evaluation_status:
            level_drift = f"CONFIRMED: {prev_pass}: {prev_disp} -> {eff_pass}: {curr_disp}"
        else:
            level_drift = f"UNCHANGED: {prev_pass}: {prev_disp} -> {eff_pass}: {curr_disp}"
    else:
        level_drift = f"INITIAL: {eff_pass}: {curr_disp}"

    question_keys = list(missing_inputs)
    if pscr_status == "UNSPECIFIED_CHECK_REQUIRED":
        question_keys.append("product_safety_or_liability_relevant")
    clarifying_questions = [CLARIFYING_QUESTIONS[k] for k in question_keys if k in CLARIFYING_QUESTIONS][:3]

    cp_scale = rules["customer_perception_scale"]
    ef_scale = rules["effect_of_failure_scale"]
    occ_scale = rules["occurrence_a_scale"]
    det_scale = rules["detection_b_scale"]
    legacy_tier = LEVEL_TO_LEGACY_TIER[effective_level]
    precautionary_hold = evaluation_status == "PROVISIONAL_MISSING_INPUTS"
    combined_missing = list(dict.fromkeys([*legacy_missing, *missing_inputs]))

    result: dict[str, Any] = {
        "standard_id": "GENERIC-4LEVEL-ESCALATION-2026",
        "pass_name": eff_pass,
        "pass_id": eff_pass,
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "evaluation_status": evaluation_status,
        "customer_perception": cp,
        "customer_perception_criteria": str(cp_scale[cp]) if cp is not None else MISSING_MARKER,
        "effect_of_failure": ef,
        "effect_of_failure_criteria": str(ef_scale[ef]) if ef is not None else MISSING_MARKER,
        "severity": severity,
        "occurrence_a": occ_a,
        "occurrence_a_criteria": str(occ_scale[occ_a]) if occ_a is not None else MISSING_MARKER,
        "detection_b": det_b,
        "detection_b_criteria": str(det_scale[det_b]) if det_b is not None else MISSING_MARKER,
        "ab_rating": ab_rating,
        "escalation_level": escalation_level,
        "escalation_level_label": escalation_level_label,
        "provisional_level_min": provisional_level_min,
        "provisional_level_max": provisional_level_max,
        "effective_matrix_level": effective_level,
        "target_functions": target_functions,
        "target_functions_cumulative": target_functions_cumulative,
        "communication_channel": communication_channel,
        "information_requirements": information_requirements,
        "required_sla": str(info_cfg["required_sla"]),
        "attachments_allowed": attachments_allowed,
        "pscr_required": pscr_required,
        "pscr_status": pscr_status,
        "email_draft_required": email_draft_required,
        "email_draft": email_draft,
        "missing_inputs": missing_inputs,
        "missing_critical_inputs": combined_missing,
        "precautionary_hold": precautionary_hold,
        "escalation_tier": legacy_tier,
        "clarifying_questions": clarifying_questions,
        "recommended_next_skills": recommended_next_skills,
        "recommended_next_skills_and_subagents": recommended_next_skills,
        "evidence_ids": ev_ids,
        "level_drift": level_drift,
        "escalation_drift": f"{level_drift} [{legacy_tier}]",
        "human_confirmation_required": True,
        "approval_status": "HUMAN_CONFIRMATION_REQUIRED",
        "autonomous_send_allowed": False,
    }
    result["rendered_markdown"] = render_escalation_markdown(result)
    history.append(result)
    case["current_escalation"] = result
    return result


def _atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = target.with_suffix(target.suffix + ".tmp")
    tmp_p.write_text(content, encoding="utf-8")
    os.replace(tmp_p, target)


def persist_escalation_and_briefing(
    case: dict[str, Any],
    result_or_workspace: dict[str, Any] | str | Path | None = None,
    master_path: Path | str | None = None,
    briefing_path: Path | str | None = None,
) -> Path | dict[str, Path]:
    """Persist escalation evaluation into case_kb_master.json and refresh case_briefing.md."""
    from case_kb_manager import DEFAULT_BRIEFING_PATH, DEFAULT_MASTER_PATH, save_master

    if isinstance(result_or_workspace, dict):
        case["current_escalation"] = result_or_workspace
        if result_or_workspace not in case.setdefault("escalation_history", []):
            case["escalation_history"].append(result_or_workspace)
        m_p = Path(master_path) if master_path is not None else DEFAULT_MASTER_PATH
        b_p = Path(briefing_path) if briefing_path is not None else DEFAULT_BRIEFING_PATH
        return save_master(case, master_path=m_p, briefing_path=b_p)

    if result_or_workspace is None:
        raw_cid = str(case.get("case_id") or "default_case").strip()
        safe_cid = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in raw_cid) or "default_case"
        ws = Path("/mnt/data/cases") / safe_cid
    else:
        ws = Path(result_or_workspace)
    ws.mkdir(parents=True, exist_ok=True)
    m_p = ws / "case_kb_master.json"
    b_p = ws / "case_briefing.md"
    save_master(case, master_path=m_p, briefing_path=b_p)
    return {"master_json": m_p, "briefing_md": b_p}


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate 4-Level Automotive Complaint Escalation (Level 0..4).")
    parser.add_argument("--workspace", type=Path, default=None, help="Case workspace directory")
    parser.add_argument("--case-id", type=str, default="default_case", help="Case ID if creating new state")
    parser.add_argument("--pass-name", type=str, default="PASS_D0", help="PASS_D0 | PASS_D2 | PASS_D3 | PASS_UPDATE")
    parser.add_argument("--inputs-json", type=str, required=True, help="JSON string with escalation inputs")
    args = parser.parse_args()

    ws = args.workspace or (Path("/mnt/data/cases") / args.case_id)
    master_p = ws / "case_kb_master.json"
    case = json.loads(master_p.read_text(encoding="utf-8")) if master_p.is_file() else {"case_id": args.case_id, "title": args.case_id}
    inputs = json.loads(args.inputs_json)
    res = evaluate_escalation(case, inputs, pass_name=args.pass_name)
    persist_escalation_and_briefing(case, ws)
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

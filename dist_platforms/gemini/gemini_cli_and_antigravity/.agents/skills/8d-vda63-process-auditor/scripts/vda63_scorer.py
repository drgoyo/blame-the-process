"""Deterministic VDA 6.3:2023 (P6 / P7) process audit scorer with asterisk downgrade rules and Frame-Lock protection.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

from typing import Any

AUTHOR = "David Oertel"
LICENSE = "MIT"

VALID_VDA63_SCORES = {0, 4, 6, 8, 10}


def score_vda63_audit(questions: list[dict[str, Any]]) -> dict[str, Any]:
    """Score VDA 6.3 P6/P7 questions using {0,4,6,8,10} and official downgrade rules."""
    evaluated = [q for q in questions if q.get("score") is not None]
    if not evaluated:
        raise ValueError("At least one evaluated VDA 6.3 question score is required.")

    by_element: dict[str, list[int]] = {}
    asterisk_four = False
    asterisk_zero = False
    non_asterisk_zero = False

    for q in evaluated:
        score = int(q["score"])
        if score not in VALID_VDA63_SCORES:
            raise ValueError(f"Invalid VDA 6.3 score {score} for {q.get('id')}. Allowed: 0, 4, 6, 8, 10.")
        elem = str(q.get("element", "P6")).upper()
        by_element.setdefault(elem, []).append(score)

        is_ast = bool(q.get("is_asterisk", False))
        if is_ast and score == 0:
            asterisk_zero = True
        elif is_ast and score == 4:
            asterisk_four = True
        elif not is_ast and score == 0:
            non_asterisk_zero = True

    total_pts = sum(sum(vals) for vals in by_element.values())
    max_pts = 10 * sum(len(vals) for vals in by_element.values())
    overall_pct = round((total_pts / max_pts) * 100.0, 2)

    element_pcts = {
        elem: round((sum(vals) / (10 * len(vals))) * 100.0, 2)
        for elem, vals in by_element.items()
    }

    if overall_pct >= 90.0:
        base_grade = "A"
    elif overall_pct >= 80.0:
        base_grade = "B"
    else:
        base_grade = "C"

    downgrade_reasons: list[str] = []
    final_grade = base_grade

    min_elem_pct = min(element_pcts.values())
    if asterisk_zero or min_elem_pct < 70.0:
        final_grade = "C"
        if asterisk_zero:
            downgrade_reasons.append("Automatic downgrade to C: (*) asterisk question scored 0.")
        if min_elem_pct < 70.0:
            downgrade_reasons.append(f"Automatic downgrade to C: evaluated element score < 70% ({min_elem_pct}%).")
    elif asterisk_four or non_asterisk_zero or (70.0 <= min_elem_pct < 80.0):
        if final_grade == "A":
            final_grade = "B"
        if asterisk_four:
            downgrade_reasons.append("Automatic downgrade to B: (*) asterisk question scored 4.")
        if non_asterisk_zero:
            downgrade_reasons.append("Automatic downgrade to B: non-asterisk question scored 0.")
        if 70.0 <= min_elem_pct < 80.0:
            downgrade_reasons.append(f"Automatic downgrade to B: evaluated element score in [70%, 80%) ({min_elem_pct}%).")

    return {
        "overall_pct": overall_pct,
        "element_pcts": element_pcts,
        "base_grade": base_grade,
        "final_grade": final_grade,
        "downgraded": final_grade != base_grade,
        "downgrade_reasons": downgrade_reasons,
        "evaluated_count": len(evaluated),
    }


def generate_frame_lock_counter_argument(
    case_id: str,
    asserted_root_cause: str,
    alternative_hypothesis: str,
) -> str:
    """Generate a 150-250 word steelman counter-argument against confirmation bias / Frame-Lock."""
    text = (
        f"Independent Frame-Lock Challenge for Case {case_id}: "
        f"The current investigation concludes that '{asserted_root_cause}' explains the reported line or field failure. "
        "Before approving external OEM submission or releasing D3 containment, challenge this conclusion from an independent VDA 6.3 auditor perspective. "
        f"First, seriously evaluate the rival mechanism '{alternative_hypothesis}'. Could subtle incoming material hardness scatter, "
        "thermal drift on an end-of-line sensor fixture, tool-holder runout, or an undocumented maintenance intervention replicate the identical "
        "defect signature during the supposedly unaffected reference window? Second, inspect whether the switch-on/switch-off validation trial "
        "truly isolated a single process variable under normal cycle-time pressure without elevated operator vigilance or manual sorting biasing the trial outcome. "
        "Third, scrutinize systemic escape and prevention controls: if Control Plan 2024 reaction triggers, calibrated gages, and Red-Rabbit challenge parts "
        "were documented before this event, why did defective units bypass end-of-line verification and reach shipment? "
        "Confirm independent post-cut-in capability across all shifts, verify boundary-sample MSA stability, and complete horizontal read-across across sister lines "
        "prior to presenting final D8 closure for human management sign-off."
    )
    return text

"""
title: Blame the Process Deterministic Quality Bridge
author: David Oertel
version: 1.2.0
license: MIT
description: Deterministic Zero-LLM-Math helper tool for Open WebUI deployments without Jupyter Code Interpreter (c=0 Binomial/Hypergeometric sample size, AIAG-VDA 2019 FMEA Action Priority H/M/L, VDA Volume 8D 12-column rubric, and D0-D3 Precautionary Escalation evaluation).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any, Optional

try:
    from pydantic import BaseModel, Field  # type: ignore[import-not-found]
except Exception:  # pragma: no cover - fallback when pydantic is absent
    BaseModel = None  # type: ignore[assignment]
    Field = None  # type: ignore[assignment]

AUTHOR = "David Oertel"
LICENSE = "MIT"
VERSION = "1.2.0"

VDA_8D_COLUMNS: tuple[str, ...] = (
    "General",
    "D1",
    "D2",
    "D3",
    "D4_O",
    "D4_N",
    "D5_O",
    "D5_N",
    "D6_O",
    "D6_N",
    "D7",
    "D8",
)


def _build_valves_class() -> type:
    if BaseModel is not None and Field is not None:

        class _PydanticValves(BaseModel):  # type: ignore[misc,valid-type]
            default_confidence: float = Field(
                default=0.95,
                description="Default statistical confidence level (0.50 to 0.9999) for c=0 zero-defect sampling plans.",
            )
            require_human_confirmation: bool = Field(
                default=True,
                description="Always stamp escalation and PPA outputs with HUMAN_CONFIRMATION_REQUIRED.",
            )

        _PydanticValves.__name__ = "Valves"
        return _PydanticValves

    @dataclass
    class _DataclassValves:
        default_confidence: float = 0.95
        require_human_confirmation: bool = True

    _DataclassValves.__name__ = "Valves"
    return _DataclassValves


class Tools:
    """Open WebUI >= v0.12.0 Python Tool exposing deterministic automotive quality gates."""

    Valves = _build_valves_class()

    def __init__(self) -> None:
        self.valves = self.Valves()

    def calculate_c0_sample_size(
        self,
        target_defect_rate: float = 0.01,
        confidence: float = 0.95,
        lot_size: int = 0,
    ) -> str:
        """Compute exact zero-defect (c=0) sample size using Binomial (infinite/stream) or Hypergeometric (finite lot N)."""
        p = float(target_defect_rate)
        conf = float(confidence if confidence else getattr(self.valves, "default_confidence", 0.95))
        n_lot = int(lot_size or 0)

        if not (0.0 < p < 1.0):
            raise ValueError("target_defect_rate must satisfy 0.0 < p < 1.0")
        if not (0.5 <= conf < 1.0):
            raise ValueError("confidence must satisfy 0.5 <= confidence < 1.0")
        if n_lot < 0:
            raise ValueError("lot_size must be >= 0 (use 0 for continuous stream Binomial calculation)")

        alpha = 1.0 - conf
        n_binom = int(math.ceil(math.log(alpha) / math.log(1.0 - p)))

        if n_lot == 0:
            payload: dict[str, Any] = {
                "method": "c=0 Binomial (continuous production stream)",
                "target_defect_rate": p,
                "confidence": conf,
                "required_sample_size_n": n_binom,
                "acceptance_number_c": 0,
                "zero_llm_math": True,
            }
            return json.dumps(payload, indent=2)

        defective_k = max(1, int(math.ceil(n_lot * p)))
        if defective_k >= n_lot:
            n_hyper = n_lot
        else:
            n_hyper = n_lot
            for cand_n in range(1, n_lot + 1):
                if cand_n > n_lot - defective_k:
                    prob_zero = 0.0
                else:
                    # Exact product prod_{i=0..cand_n-1} (N - K - i) / (N - i)
                    log_prob = 0.0
                    for idx in range(cand_n):
                        log_prob += math.log(n_lot - defective_k - idx) - math.log(n_lot - idx)
                    prob_zero = math.exp(log_prob)
                if prob_zero <= alpha:
                    n_hyper = cand_n
                    break

        payload = {
            "method": "c=0 Hypergeometric (finite lot)",
            "lot_size_N": n_lot,
            "assumed_defectives_K": defective_k,
            "target_defect_rate": p,
            "confidence": conf,
            "required_sample_size_n": n_hyper,
            "binomial_reference_n": n_binom,
            "acceptance_number_c": 0,
            "zero_llm_math": True,
        }
        return json.dumps(payload, indent=2)

    def calculate_fmea_action_priority(
        self,
        severity: int,
        occurrence: int,
        detection: int,
    ) -> str:
        """Compute official AIAG-VDA FMEA 2019 Action Priority (H, M, or L). Never computes obsolete RPN."""
        s = int(severity)
        o = int(occurrence)
        d = int(detection)
        for label, val in (("Severity", s), ("Occurrence", o), ("Detection", d)):
            if not 1 <= val <= 10:
                raise ValueError(f"{label} rank must be between 1 and 10 inclusive (got {val})")

        if s >= 9:
            if o >= 8:
                ap = "H"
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

        return json.dumps(
            {
                "severity": s,
                "occurrence": o,
                "detection": d,
                "action_priority": ap,
                "legacy_rpn_prohibited": True,
                "mandatory_prevention_or_detection_upgrade": ap == "H",
                "rationale": f"AIAG-VDA 2019 AP lookup (S={s}, O={o}, D={d}) -> {ap}",
            },
            indent=2,
        )

    def evaluate_vda_8d_rubric(self, column_statuses_json: str) -> str:
        """Score 12 VDA Volume 8D columns: unweighted Basic (1 NOK => overall NOK) + Excellence %."""
        parsed = json.loads(column_statuses_json)
        col_results: dict[str, dict[str, Any]] = {}
        nok_columns: list[str] = []
        exc_scores: list[float] = []

        for col in VDA_8D_COLUMNS:
            raw = parsed.get(col, {})
            if isinstance(raw, str):
                basic = "OK" if raw.strip().upper() == "OK" else "NOK"
                exc = 100.0 if basic == "OK" else 0.0
            else:
                basic = "OK" if str(raw.get("basic", "NOK")).strip().upper() == "OK" else "NOK"
                exc = float(raw.get("excellence_pct", 100.0 if basic == "OK" else 0.0))
            exc = max(0.0, min(100.0, exc))
            if basic != "OK":
                nok_columns.append(col)
            exc_scores.append(exc)
            col_results[col] = {"basic": basic, "excellence_pct": round(exc, 1)}

        overall_basic = "OK" if len(nok_columns) == 0 else "NOK"
        overall_exc = round(sum(exc_scores) / len(exc_scores), 1)
        return json.dumps(
            {
                "overall_basic": overall_basic,
                "overall_excellence_pct": overall_exc,
                "nok_columns": nok_columns,
                "columns": col_results,
                "rule_enforced": "Unweighted Basic across 12 VDA Volume 8D columns (1 NOK => overall NOK)",
            },
            indent=2,
        )

    def evaluate_initial_escalation(
        self,
        safety_regulatory_risk: Optional[bool] = None,
        field_exposure: Optional[bool] = None,
        multi_oem_impact: Optional[bool] = None,
        clean_point_established: Optional[bool] = None,
        line_stop_risk: bool = False,
        fmea_severity: int = 5,
    ) -> str:
        """Evaluate D0-D3 escalation tier (L0_GREEN..L3_RED) enforcing Precautionary Hold when critical fields are None."""
        missing: list[str] = []
        for key, val in (
            ("safety_regulatory_risk", safety_regulatory_risk),
            ("field_exposure", field_exposure),
            ("multi_oem_impact", multi_oem_impact),
            ("clean_point_established", clean_point_established),
        ):
            if val is None:
                missing.append(key)

        precautionary_hold = len(missing) > 0
        sev = int(fmea_severity)

        if safety_regulatory_risk is True or sev >= 9:
            severity_level = "SEV-4" if sev >= 10 or (safety_regulatory_risk and field_exposure) else "SEV-3"
        elif line_stop_risk or sev == 8:
            severity_level = "SEV-3"
        elif sev >= 6:
            severity_level = "SEV-2"
        else:
            severity_level = "SEV-1"

        if field_exposure is True or multi_oem_impact is True:
            scope_level = "SCOPE-4"
        elif line_stop_risk or clean_point_established is False:
            scope_level = "SCOPE-3"
        elif precautionary_hold:
            scope_level = "SCOPE-2"
        else:
            scope_level = "SCOPE-1"

        if safety_regulatory_risk is True and (field_exposure is True or multi_oem_impact is True or sev >= 10):
            tier = "L3_RED"
            sla = "< 2 hours"
        elif safety_regulatory_risk is None:
            tier = "L2_ORANGE"
            sla = "< 4 hours"
        elif safety_regulatory_risk is True or line_stop_risk or scope_level in {"SCOPE-3", "SCOPE-4"}:
            tier = "L2_ORANGE"
            sla = "< 4 hours"
        elif precautionary_hold or severity_level in {"SEV-2", "SEV-3"}:
            tier = "L1_YELLOW"
            sla = "< 24 hours"
        else:
            tier = "L0_GREEN"
            sla = "Standard OEM Portal SLA"

        return json.dumps(
            {
                "escalation_tier": tier,
                "severity_level": severity_level,
                "scope_level": scope_level,
                "precautionary_hold": precautionary_hold,
                "missing_critical_inputs": missing,
                "required_sla": sla,
                "pscr_review_required": tier in {"L2_ORANGE", "L3_RED"} and (safety_regulatory_risk is not False),
                "human_confirmation_required": bool(getattr(self.valves, "require_human_confirmation", True)),
            },
            indent=2,
        )

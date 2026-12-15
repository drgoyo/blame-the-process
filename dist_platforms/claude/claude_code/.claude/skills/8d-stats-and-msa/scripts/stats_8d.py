"""Deterministic automotive quality & problem-solving statistics engine (Zero-LLM-Math).

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from scipy import stats

AUTHOR = "drgoyo"
LICENSE = "MIT"

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def compute_verified_rate_or_ppm(
    *,
    defect_count: int | float | str | None,
    denominator: int | float | str | None,
    metric: str = "PPM",
    unit: str = "pcs",
    expected_unit: str | None = None,
    component_ref: str = "[MISSING INPUT]",
    expected_component_ref: str | None = None,
    period: str = "[MISSING INPUT]",
    population: str = "[MISSING INPUT]",
    source_ev_id: str | None = None,
    decimals: int = 2,
) -> dict[str, Any]:
    """Calculation Contract: validate context, 0 vs. MISSING (None) vs. N/A, denominator > 0, and output-stage rounding."""
    m_up = metric.strip().upper()
    if m_up not in {"PPM", "PERCENT", "RATIO"}:
        raise ValueError(f"Unsupported metric {metric!r}; expected PPM, PERCENT, or RATIO")

    if defect_count == "N/A" or denominator == "N/A":
        return {
            "status": "NOT_APPLICABLE",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "reason": "Metric marked as not applicable (N/A).",
        }
    if defect_count is None or denominator is None:
        return {
            "status": "MISSING_INPUT",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "missing_fields": [
                k for k, v in (("defect_count", defect_count), ("denominator", denominator)) if v is None
            ],
            "reason": "Missing input quantity (None is never silently treated as 0).",
        }

    if expected_unit is not None and unit.strip().lower() != expected_unit.strip().lower():
        return {
            "status": "BINDING_MISMATCH",
            "error_code": "UNIT_MISMATCH",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "reason": f"Unit mismatch: value carries '{unit}', expected '{expected_unit}'.",
        }
    if expected_component_ref is not None and component_ref.strip().lower() != expected_component_ref.strip().lower():
        return {
            "status": "BINDING_MISMATCH",
            "error_code": "COMPONENT_MISMATCH",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "reason": f"Component binding mismatch: value belongs to '{component_ref}', expected '{expected_component_ref}'.",
        }

    num = float(defect_count)
    den = float(denominator)
    if den <= 0.0:
        return {
            "status": "INVALID_DENOMINATOR",
            "error_code": "ZERO_OR_NEGATIVE_DENOMINATOR",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "reason": f"Invalid denominator ({denominator}): division by zero or negative inspection size.",
        }
    if num < 0.0 or num > den:
        return {
            "status": "PLAUSIBILITY_ERROR",
            "error_code": "NUMERATOR_OUT_OF_BOUNDS",
            "metric": m_up,
            "value": None,
            "raw_unrounded": None,
            "reason": f"Implausible quantities: defect_count ({num}) outside [0, denominator={den}].",
        }

    raw_ratio = num / den
    scale = 1_000_000.0 if m_up == "PPM" else (100.0 if m_up == "PERCENT" else 1.0)
    raw_val = raw_ratio * scale
    return {
        "status": "OK",
        "metric": m_up,
        "value": round(raw_val, decimals),
        "raw_unrounded": raw_val,
        "unit": unit,
        "component_ref": component_ref,
        "denominator": den,
        "defect_count": num,
        "period": period,
        "population": population,
        "source_ev_id": source_ev_id,
    }


def pareto_analysis(counts: dict[str, float] | Sequence[tuple[str, float]]) -> dict[str, Any]:
    """Compute sorted Pareto table with individual and cumulative percentages."""
    pairs = list(counts.items()) if isinstance(counts, dict) else list(counts)
    sorted_pairs = sorted(pairs, key=lambda x: float(x[1]), reverse=True)
    total = float(sum(float(v) for _, v in sorted_pairs))
    if total <= 0:
        return {"total": 0.0, "items": [], "vital_few_80pct": []}

    items: list[dict[str, Any]] = []
    cum = 0.0
    vital_few: list[str] = []
    for name, raw_val in sorted_pairs:
        val = float(raw_val)
        pct = (val / total) * 100.0
        cum += pct
        items.append(
            {
                "category": str(name),
                "count": val,
                "pct": round(pct, 2),
                "cumulative_pct": round(min(cum, 100.0), 2),
            }
        )
        if cum <= 80.0 or not vital_few:
            vital_few.append(str(name))

    return {
        "total": total,
        "items": items,
        "vital_few_80pct": vital_few,
    }


def msa_type1_cg_cgk(
    readings: Sequence[float],
    reference_value: float,
    tolerance: float,
    study_width_k: float = 0.2,
    u_ms: float | None = None,
    u_mp: float | None = None,
) -> dict[str, Any]:
    """Calculate MSA Type 1 / ISO 22514-7 (VDA 5) gage capability indices Cg, Cgk, %Q_MS, and %Q_MP."""
    arr = np.asarray(readings, dtype=float)
    if arr.size < 2:
        raise ValueError("MSA Type 1 requires at least 2 repeated readings.")
    if tolerance <= 0:
        raise ValueError("Tolerance must be positive.")

    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr, ddof=1))
    bias = abs(mean_val - float(reference_value))

    if std_val == 0.0:
        cg = float("inf")
        cgk = float("inf")
        q_ms_pct = 0.0
        q_mp_pct = 0.0
    else:
        cg = (study_width_k * float(tolerance)) / (6.0 * std_val)
        cgk = ((0.5 * study_width_k * float(tolerance)) - bias) / (3.0 * std_val)
        q_ms_pct = ((2.0 * u_ms if u_ms is not None else 4.0 * std_val) / float(tolerance)) * 100.0
        q_mp_pct = ((2.0 * u_mp if u_mp is not None else 4.0 * std_val) / float(tolerance)) * 100.0

    capable = bool(cg >= 1.33 and cgk >= 1.33)
    return {
        "n": int(arr.size),
        "mean": round(mean_val, 6),
        "bias": round(bias, 6),
        "std_dev": round(std_val, 6),
        "cg": round(cg, 4) if math.isfinite(cg) else cg,
        "cgk": round(cgk, 4) if math.isfinite(cgk) else cgk,
        "q_ms_pct": round(q_ms_pct, 2),
        "q_mp_pct": round(q_mp_pct, 2),
        "capable": capable,
        "criterion": "Cg >= 1.33 and Cgk >= 1.33",
    }


def vda5_uncertainty_budget(
    *,
    tolerance: float,
    u_cal: float = 0.0,
    u_evr: float = 0.0,
    u_bi: float = 0.0,
    u_lin: float = 0.0,
    u_av: float = 0.0,
    u_gv: float = 0.0,
    u_obj: float = 0.0,
    u_t: float = 0.0,
    k_coverage: float = 2.0,
) -> dict[str, Any]:
    """ISO 22514-7 / VDA Volume 5 expanded measurement uncertainty budget (%Q_MS <= 15%, %Q_MP <= 30%)."""
    if tolerance <= 0:
        raise ValueError("Tolerance must be positive.")
    u_ms = math.sqrt(max(0.0, u_cal**2 + u_evr**2 + u_bi**2 + u_lin**2))
    u_mp = math.sqrt(max(0.0, u_ms**2 + u_av**2 + u_gv**2 + u_obj**2 + u_t**2))
    big_u_ms = k_coverage * u_ms
    big_u_mp = k_coverage * u_mp
    q_ms_pct = (2.0 * big_u_ms / tolerance) * 100.0
    q_mp_pct = (2.0 * big_u_mp / tolerance) * 100.0
    capable = bool(q_ms_pct <= 15.0 and q_mp_pct <= 30.0)
    return {
        "u_ms": round(u_ms, 6),
        "u_mp": round(u_mp, 6),
        "U_MS": round(big_u_ms, 6),
        "U_MP": round(big_u_mp, 6),
        "q_ms_pct": round(q_ms_pct, 2),
        "q_mp_pct": round(q_mp_pct, 2),
        "q_ms_limit_pct": 15.0,
        "q_mp_limit_pct": 30.0,
        "capable": capable,
        "verdict": "CAPABLE" if capable else "NOT_CAPABLE",
    }


def msa_vda5_gage_rr(
    measurements: Sequence[Sequence[Sequence[float]]] | None = None,
    *,
    tolerance: float,
    ev: float | None = None,
    av: float | None = None,
    pv: float | None = None,
) -> dict[str, Any]:
    """Compute Gage R&R (%GRR / Q_MP) either from raw [operator][part][trial] readings or variance components."""
    if tolerance <= 0:
        raise ValueError("Tolerance must be positive.")

    if measurements is not None:
        arr = np.asarray(measurements, dtype=float)
        if arr.ndim != 3:
            raise ValueError("measurements must have shape (operators, parts, trials).")
        n_op, n_part, n_rep = arr.shape
        if n_op < 2 or n_part < 2 or n_rep < 2:
            raise ValueError("Need at least 2 operators, 2 parts, and 2 replicates.")
        part_means = np.mean(arr, axis=(0, 2))
        op_means = np.mean(arr, axis=(1, 2))
        grand_mean = np.mean(arr)

        within_var = float(np.mean(np.var(arr, axis=2, ddof=1)))
        ev = math.sqrt(max(within_var, 0.0))

        ss_op = n_part * n_rep * float(np.sum((op_means - grand_mean) ** 2))
        ms_op = ss_op / max(n_op - 1, 1)
        cell_means = np.mean(arr, axis=2)
        part_op_means = cell_means - op_means[:, None] - part_means[None, :] + grand_mean
        ss_inter = n_rep * float(np.sum(part_op_means**2))
        ms_inter = ss_inter / max((n_op - 1) * (n_part - 1), 1)
        av_var = max((ms_op - ms_inter) / (n_part * n_rep), 0.0)
        av = math.sqrt(av_var)

        ss_part = n_op * n_rep * float(np.sum((part_means - grand_mean) ** 2))
        ms_part = ss_part / max(n_part - 1, 1)
        pv_var = max((ms_part - ms_inter) / (n_op * n_rep), 0.0)
        pv = math.sqrt(pv_var)

    if ev is None or av is None:
        raise ValueError("Provide either 3D measurements or explicit ev and av components.")

    grr_sigma = math.sqrt(ev**2 + av**2)
    grr_6sigma = 6.0 * grr_sigma
    q_mp_pct = (grr_6sigma / float(tolerance)) * 100.0
    tv = math.sqrt(grr_sigma**2 + (pv or 0.0) ** 2)
    pct_sv = (grr_sigma / tv * 100.0) if tv > 0 else 0.0
    ndc = int(1.41 * ((pv or 0.0) / grr_sigma)) if grr_sigma > 0 and pv is not None else 0

    if q_mp_pct <= 10.0:
        verdict = "CAPABLE"
    elif q_mp_pct <= 30.0:
        verdict = "CONDITIONALLY_CAPABLE"
    else:
        verdict = "NOT_CAPABLE"

    return {
        "ev": round(float(ev), 6),
        "av": round(float(av), 6),
        "pv": round(float(pv), 6) if pv is not None else None,
        "grr_sigma": round(grr_sigma, 6),
        "pct_tolerance_grr": round(q_mp_pct, 2),
        "q_mp_pct": round(q_mp_pct, 2),
        "pct_study_var": round(pct_sv, 2),
        "ndc": ndc,
        "verdict": verdict,
    }


def cohens_kappa(rater_a: Sequence[Any], rater_b: Sequence[Any]) -> dict[str, Any]:
    """Compute Cohen's Kappa agreement statistic for attribute inspection / NTF validation."""
    if len(rater_a) != len(rater_b) or not rater_a:
        raise ValueError("Rater lists must have equal non-zero length.")

    n = len(rater_a)
    labels = sorted(set(rater_a) | set(rater_b), key=str)
    matches = sum(1 for a, b in zip(rater_a, rater_b) if a == b)
    p_o = matches / n

    p_e = 0.0
    for lbl in labels:
        p_a = sum(1 for a in rater_a if a == lbl) / n
        p_b = sum(1 for b in rater_b if b == lbl) / n
        p_e += p_a * p_b

    if abs(1.0 - p_e) < 1e-12:
        kappa = 1.0 if abs(p_o - 1.0) < 1e-12 else 0.0
    else:
        kappa = (p_o - p_e) / (1.0 - p_e)

    if kappa >= 0.75:
        status = "CAPABLE"
    elif kappa >= 0.60:
        status = "MARGINAL"
    else:
        status = "NOT_CAPABLE"

    return {
        "n": n,
        "observed_agreement": round(p_o, 4),
        "expected_agreement": round(p_e, 4),
        "kappa": round(kappa, 4),
        "status": status,
        "threshold": 0.75,
    }


def fleiss_kappa(ratings_matrix: Sequence[Sequence[Any]]) -> dict[str, Any]:
    """Fleiss' Kappa for `N` items rated by `m >= 2` appraisers across discrete categories."""
    if len(ratings_matrix) < 2:
        raise ValueError("fleiss_kappa requires >= 2 rated items")
    raw = [list(r) for r in ratings_matrix]
    if any(len(r) != len(raw[0]) or len(r) < 2 for r in raw):
        raise ValueError("All rows in ratings_matrix must have equal length >= 2")

    n_items = len(raw)
    m_raters = len(raw[0])
    categories = sorted({val for row in raw for val in row}, key=str)
    if len(categories) == 1:
        return {
            "n_items": n_items,
            "n_raters": m_raters,
            "kappa": 1.0,
            "observed_agreement": 1.0,
            "expected_agreement": 1.0,
            "verdict": "PREFERRED_D3_SORTING",
        }
    cat_idx = {c: j for j, c in enumerate(categories)}
    counts = np.zeros((n_items, len(categories)), dtype=float)
    for i, row in enumerate(raw):
        for val in row:
            counts[i, cat_idx[val]] += 1.0

    p_j = np.sum(counts, axis=0) / float(n_items * m_raters)
    p_i = (np.sum(counts * counts, axis=1) - float(m_raters)) / float(m_raters * (m_raters - 1))
    p_bar = float(np.mean(p_i))
    p_e = float(np.sum(p_j * p_j))
    kappa = 1.0 if abs(1.0 - p_e) < 1e-12 else (p_bar - p_e) / (1.0 - p_e)

    if kappa >= 0.90:
        verdict = "PREFERRED_D3_SORTING"
    elif kappa >= 0.75:
        verdict = "ACCEPTABLE"
    elif kappa >= 0.70:
        verdict = "MARGINAL"
    else:
        verdict = "NOT_ACCEPTABLE"

    return {
        "n_items": n_items,
        "n_raters": m_raters,
        "categories": categories,
        "observed_agreement": round(p_bar, 4),
        "expected_agreement": round(p_e, 4),
        "kappa": round(float(kappa), 4),
        "verdict": verdict,
    }


def attribute_agreement_analysis(
    appraiser_trials: dict[str, Sequence[Sequence[Any]]],
    reference_standard: Sequence[Any] | None = None,
    *,
    good_label: Any = "OK",
    bad_label: Any = "NOK",
) -> dict[str, Any]:
    """4-Perspective Attribute Agreement Analysis + Asymmetric D3 Miss/False-Alarm Risk."""
    if not appraiser_trials:
        raise ValueError("appraiser_trials cannot be empty")
    op_names = list(appraiser_trials.keys())
    norm_trials: dict[str, list[list[Any]]] = {}
    n_parts: int | None = len(reference_standard) if reference_standard is not None else None

    for op, mat in appraiser_trials.items():
        rows = [list(r) for r in mat]
        if not rows:
            raise ValueError(f"Empty trials for appraiser {op!r}")
        if n_parts is not None and len(rows) == n_parts and len(rows[0]) != n_parts:
            rows = [list(col) for col in zip(*rows)]
        if n_parts is None:
            n_parts = len(rows[0])
        if any(len(t) != n_parts for t in rows):
            raise ValueError(f"Inconsistent part count for appraiser {op!r}; expected {n_parts}")
        norm_trials[op] = rows

    assert n_parts is not None and n_parts >= 2

    within_appraiser: dict[str, dict[str, Any]] = {}
    for op, trials in norm_trials.items():
        consistent = sum(1 for i in range(n_parts) if len({t[i] for t in trials}) == 1)
        item_matrix = [[t[i] for t in trials] for i in range(n_parts)]
        fk = fleiss_kappa(item_matrix)["kappa"] if len(trials) >= 2 else 1.0
        within_appraiser[op] = {
            "matched_parts": consistent,
            "total_parts": n_parts,
            "agreement_pct": round(100.0 * consistent / n_parts, 2),
            "fleiss_kappa": fk,
        }

    all_columns_per_part = [
        [t[i] for op in op_names for t in norm_trials[op]]
        for i in range(n_parts)
    ]
    between_matched = sum(1 for row in all_columns_per_part if len(set(row)) == 1)
    between_fk = fleiss_kappa(all_columns_per_part)

    each_vs_std: dict[str, dict[str, Any]] | None = None
    all_vs_std: dict[str, Any] | None = None
    if reference_standard is not None:
        std_list = list(reference_standard)
        each_vs_std = {}
        total_bad_evals = 0
        total_false_accepts = 0
        total_good_evals = 0
        total_false_rejects = 0

        for op, trials in norm_trials.items():
            matched_std = sum(1 for i in range(n_parts) if all(t[i] == std_list[i] for t in trials))
            flat_op = [t[i] for t in trials for i in range(n_parts)]
            flat_std = [std_list[i] for _ in trials for i in range(n_parts)]
            ck = cohens_kappa(flat_op, flat_std)["kappa"]

            bad_evals = sum(1 for s in flat_std if s == bad_label)
            false_acc = sum(1 for o, s in zip(flat_op, flat_std) if s == bad_label and o == good_label)
            good_evals = sum(1 for s in flat_std if s == good_label)
            false_rej = sum(1 for o, s in zip(flat_op, flat_std) if s == good_label and o == bad_label)

            total_bad_evals += bad_evals
            total_false_accepts += false_acc
            total_good_evals += good_evals
            total_false_rejects += false_rej

            each_vs_std[op] = {
                "matched_parts": matched_std,
                "total_parts": n_parts,
                "agreement_pct": round(100.0 * matched_std / n_parts, 2),
                "kappa_vs_standard": ck,
                "miss_rate_false_accept_pct": round(100.0 * false_acc / bad_evals, 2) if bad_evals > 0 else None,
                "false_alarm_false_reject_pct": round(100.0 * false_rej / good_evals, 2) if good_evals > 0 else None,
            }

        all_matched_std = sum(1 for i in range(n_parts) if all(v == std_list[i] for v in all_columns_per_part[i]))
        miss_pct = round(100.0 * total_false_accepts / total_bad_evals, 2) if total_bad_evals > 0 else None
        fa_pct = round(100.0 * total_false_rejects / total_good_evals, 2) if total_good_evals > 0 else None
        d3_sorting_safe = bool((miss_pct is not None and miss_pct == 0.0) and between_fk["kappa"] >= 0.75)
        all_vs_std = {
            "matched_parts": all_matched_std,
            "total_parts": n_parts,
            "agreement_pct": round(100.0 * all_matched_std / n_parts, 2),
            "overall_miss_rate_false_accept_pct": miss_pct,
            "overall_false_alarm_false_reject_pct": fa_pct,
            "d3_100pct_sorting_approved": d3_sorting_safe,
            "d3_risk_note": (
                "CRITICAL (Customer Escape Risk): Miss Rate > 0% — known defective parts were passed as OK!"
                if (miss_pct is not None and miss_pct > 0.0)
                else "0% Miss Rate verified on reference challenge parts."
            ),
        }

    return {
        "n_parts": n_parts,
        "appraisers": op_names,
        "within_appraisers": within_appraiser,
        "between_appraisers": {
            "matched_parts": between_matched,
            "total_parts": n_parts,
            "agreement_pct": round(100.0 * between_matched / n_parts, 2),
            "fleiss_kappa": between_fk["kappa"],
            "verdict": between_fk["verdict"],
        },
        "each_appraiser_vs_standard": each_vs_std,
        "all_appraisers_vs_standard": all_vs_std,
    }


def spc_capability(
    values: Sequence[float],
    *,
    lsl: float | None = None,
    usl: float | None = None,
    within_sigma: float | None = None,
) -> dict[str, Any]:
    """Compute Pp/Ppk, Cp/Cpk, and Shapiro-Wilk normality check per AIAG-VDA SPC."""
    arr = np.asarray(values, dtype=float)
    if arr.size < 3:
        raise ValueError("SPC capability requires at least 3 observations.")
    if lsl is None and usl is None:
        raise ValueError("At least one specification limit (lsl or usl) must be provided.")

    mean_val = float(np.mean(arr))
    std_overall = float(np.std(arr, ddof=1))
    sigma_w = float(within_sigma) if within_sigma is not None else std_overall

    def _indices(sigma: float) -> tuple[float | None, float | None]:
        if sigma <= 0:
            return None, None
        two_sided = (usl - lsl) / (6.0 * sigma) if (lsl is not None and usl is not None) else None
        candidates = []
        if usl is not None:
            candidates.append((usl - mean_val) / (3.0 * sigma))
        if lsl is not None:
            candidates.append((mean_val - lsl) / (3.0 * sigma))
        one_sided = min(candidates) if candidates else None
        return two_sided, one_sided

    pp, ppk = _indices(std_overall)
    cp, cpk = _indices(sigma_w)

    if 3 <= arr.size <= 5000 and std_overall > 0:
        shapiro_stat, shapiro_p = stats.shapiro(arr)
        is_normal = bool(shapiro_p >= 0.05)
    else:
        shapiro_stat, shapiro_p, is_normal = 1.0, 1.0, True

    return {
        "n": int(arr.size),
        "mean": round(mean_val, 6),
        "std_overall": round(std_overall, 6),
        "sigma_within": round(sigma_w, 6),
        "pp": round(pp, 4) if pp is not None else None,
        "ppk": round(ppk, 4) if ppk is not None else None,
        "cp": round(cp, 4) if cp is not None else None,
        "cpk": round(cpk, 4) if cpk is not None else None,
        "shapiro_stat": round(float(shapiro_stat), 4),
        "shapiro_p": round(float(shapiro_p), 6),
        "is_normal": is_normal,
    }


def two_group_comparison(group_a: Sequence[float], group_b: Sequence[float]) -> dict[str, Any]:
    """Compare two samples (e.g. Good vs. Bad / Pre vs. Post) using Welch-t, Mann-Whitney U, and Levene."""
    a = np.asarray(group_a, dtype=float)
    b = np.asarray(group_b, dtype=float)
    if a.size < 2 or b.size < 2:
        raise ValueError("Both groups require at least 2 observations.")

    t_stat, welch_p = stats.ttest_ind(a, b, equal_var=False)
    u_stat, mwu_p = stats.mannwhitneyu(a, b, alternative="two-sided")
    lev_stat, lev_p = stats.levene(a, b)

    return {
        "n_a": int(a.size),
        "n_b": int(b.size),
        "mean_a": round(float(np.mean(a)), 6),
        "mean_b": round(float(np.mean(b)), 6),
        "welch_t_stat": round(float(t_stat), 4),
        "welch_p_value": round(float(welch_p), 6),
        "mann_whitney_u": round(float(u_stat), 4),
        "mann_whitney_p_value": round(float(mwu_p), 6),
        "levene_stat": round(float(lev_stat), 4),
        "levene_p_value": round(float(lev_p), 6),
        "significant_shift_alpha_0_05": bool(min(welch_p, mwu_p) < 0.05),
    }


def fisher_exact_2x2(table: Sequence[Sequence[int]]) -> dict[str, Any]:
    """Run exact two-sided Fisher test on a 2x2 contingency table."""
    odds_ratio, p_val = stats.fisher_exact(table, alternative="two-sided")
    return {
        "odds_ratio": round(float(odds_ratio), 6) if math.isfinite(odds_ratio) else None,
        "p_value": round(float(p_val), 8),
        "significant_alpha_0_05": bool(p_val < 0.05),
    }


def benjamini_hochberg_fdr(p_values: Sequence[float], alpha: float = 0.05) -> dict[str, Any]:
    """Control False Discovery Rate across multiple D4 hypothesis tests."""
    m = len(p_values)
    if m == 0:
        raise ValueError("p_values must be non-empty.")
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    running_min = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_idx, p = indexed[rank_idx]
        rank = rank_idx + 1
        candidate = min(1.0, float(p) * m / rank)
        running_min = min(running_min, candidate)
        adj[orig_idx] = round(running_min, 8)
    rejected = [val <= alpha for val in adj]
    return {
        "alpha": alpha,
        "adjusted_p_values": adj,
        "rejected": rejected,
        "rejected_count": sum(1 for r in rejected if r),
    }


def c0_sample_size_binomial(p_max: float, confidence: float = 0.95) -> int:
    """Exact c=0 zero-acceptance binomial sample size n = ceil(ln(1-C) / ln(1-p_max))."""
    if not (0.0 < p_max < 1.0):
        raise ValueError("p_max must lie strictly between 0 and 1.")
    if not (0.0 < confidence < 1.0):
        raise ValueError("confidence must lie strictly between 0 and 1.")
    return math.ceil(math.log(1.0 - confidence) / math.log(1.0 - p_max))


def c0_sample_size_hypergeometric(
    lot_size: int,
    p_max: float,
    confidence: float = 0.95,
) -> int:
    """Exact c=0 finite-lot hypergeometric sample size where P(X=0) <= 1 - confidence."""
    if lot_size < 1:
        raise ValueError("lot_size must be positive.")
    if not (0.0 < p_max < 1.0):
        raise ValueError("p_max must lie strictly between 0 and 1.")
    if not (0.0 < confidence < 1.0):
        raise ValueError("confidence must lie strictly between 0 and 1.")

    defects_in_lot = max(1, math.ceil(lot_size * p_max))
    target_alpha = 1.0 - confidence
    for n in range(1, lot_size + 1):
        p_zero = float(stats.hypergeom.pmf(0, lot_size, defects_in_lot, n))
        if p_zero <= target_alpha + 1e-12:
            return n
    return lot_size


# Optional Minitab SPC/Sixpack/ANOVA Engine Re-Exports (guarded cleanly for standalone use in 8d-case-core)
try:
    from spc_minitab_engine import (  # noqa: F401
        MINITAB_SPC_CONSTANTS,
        c4_exact,
        compute_capability_minitab,
        d2_constant,
        d3_constant,
        estimate_sigma_minitab,
        fit_box_cox_minitab,
        fit_johnson_minitab,
        get_minitab_constants,
        identify_distribution_minitab,
        run_special_cause_tests,
    )
    from capability_sixpack_plot import (  # noqa: F401
        register_chart_in_case_log,
        render_capability_sixpack_png,
        render_distribution_id_grid_png,
    )
    from msa_anova import (  # noqa: F401
        msa_gage_rr_anova,
        render_gage_rr_sixpack_png,
    )
    from spc_msa_interpreter import (  # noqa: F401
        interpret_capability_sixpack,
        interpret_gage_rr_anova,
    )
except ImportError:
    pass

#!/usr/bin/env python3
"""Minitab Crossed Gage R&R (2-Way Random-Effects ANOVA Method) & 6-Panel Plot Engine.

Replicates Minitab `Stat > Quality Tools > Gage Study > Gage R&R Study (Crossed)` in pure `numpy`/`scipy`:
- Balanced 2-way ANOVA (`Part`, `Operator`, `Part*Operator`, `Repeatability`).
- Automatic interaction pooling into `Repeatability` when `p_interaction > alpha_to_remove_interaction`
  (`0.25` Minitab default, configurable).
- Negative variance components floored at `0.0`.
- Full Variance Components (`VarComp`, `%Contribution`) & Gage Evaluation (`StdDev`, `StudyVar = 6*s`,
  `%StudyVar`, `%Tolerance`) tables + Minitab truncated `ndc = max(1, int(floor(1.41 * sigma_part / sigma_grr)))`.
- Xbar & R Chart by Operator statistics including `xbar_pct_outside_limits` (anti-trap discrimination metric!)
  and optional 6-panel Gage R&R PNG plot registered as `CALC-xxx`.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import math
from pathlib import Path
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg", force=False)
from matplotlib.figure import Figure  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from capability_sixpack_plot import (  # noqa: E402
    COLOR_ALERT,
    COLOR_BG,
    COLOR_NEUTRAL,
    COLOR_OK,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_WARN,
    _atomic_save_figure,
    _resolve_chart_output_path,
    register_chart_in_case_log,
)
from spc_minitab_engine import get_minitab_constants  # noqa: E402


def render_gage_rr_sixpack_png(
    grr_result: dict[str, Any],
    *,
    output_path: str | Path | None = None,
    case: dict[str, Any] | None = None,
    workspace_dir: str | Path | None = None,
    discipline: str = "D2",
    dpi: int = 160,
) -> dict[str, Any]:
    """Render Minitab 6-Panel Gage R&R (ANOVA) Report PNG and register as `CALC-xxx`."""
    target_path, calc_id = _resolve_chart_output_path(
        prefix="gage_rr_sixpack",
        output_path=output_path,
        case=case,
        workspace_dir=workspace_dir,
    )

    part_labels = grr_result["design"]["part_labels"]
    op_labels = grr_result["design"]["operator_labels"]
    cell_means = np.asarray(grr_result["_cell_means_part_by_op"], dtype=float)  # shape (a, b)
    cell_ranges = np.asarray(grr_result["_cell_ranges_part_by_op"], dtype=float)  # shape (a, b)
    raw_cube = np.asarray(grr_result["_raw_cube"], dtype=float)  # shape (a, b, r)
    a, b, _ = raw_cube.shape

    fig = Figure(figsize=(13.6, 8.8), dpi=dpi, facecolor=COLOR_BG)
    axes = fig.subplots(3, 2)
    fig.subplots_adjust(hspace=0.40, wspace=0.24, top=0.91, bottom=0.07, left=0.06, right=0.97)

    eval_tbl = grr_result["gage_evaluation"]
    vc_tbl = grr_result["variance_components"]
    grr_sv = eval_tbl["total_gage_rr"]["pct_study_var"]
    grr_tol = eval_tbl["total_gage_rr"]["pct_tolerance"]
    fig.suptitle(
        f"Minitab Gage R&R (Crossed ANOVA) | %StudyVar={grr_sv:.2f}% | %Tol={grr_tol if grr_tol is not None else 'N/A'} | ndc={grr_result['ndc']}",
        fontsize=11.5,
        fontweight="bold",
        color=COLOR_PRIMARY,
    )

    # 1. Components of Variation (Top-Left)
    ax_comp = axes[0, 0]
    ax_comp.set_facecolor("#FFFFFF")
    cats = ["Gage R&R", "Repeat", "Reprod", "Part-to-Part"]
    keys = ["total_gage_rr", "repeatability", "reproducibility", "part_to_part"]
    x_pos = np.arange(len(cats))
    contrib_vals = [vc_tbl[k]["pct_contribution"] for k in keys]
    sv_vals = [eval_tbl[k]["pct_study_var"] for k in keys]
    tol_vals = [eval_tbl[k]["pct_tolerance"] for k in keys]
    has_tol = all(v is not None for v in tol_vals)

    w = 0.25 if has_tol else 0.34
    ax_comp.bar(x_pos - w, contrib_vals, width=w, color=COLOR_PRIMARY, label="%Contribution")
    ax_comp.bar(x_pos, sv_vals, width=w, color=COLOR_SECONDARY, label="%Study Var")
    if has_tol:
        ax_comp.bar(x_pos + w, [float(v) for v in tol_vals], width=w, color=COLOR_WARN, label="%Tolerance")
    ax_comp.set_xticks(x_pos)
    ax_comp.set_xticklabels(cats, fontsize=7.8)
    ax_comp.set_ylabel("Percent (%)", fontsize=8)
    ax_comp.set_title("Components of Variation", fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_comp.legend(loc="upper left", fontsize=7)
    ax_comp.grid(True, axis="y", linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)

    # 2. Response by Part (Top-Right)
    ax_part = axes[0, 1]
    ax_part.set_facecolor("#FFFFFF")
    px = np.arange(1, a + 1)
    for i in range(a):
        pts = raw_cube[i].ravel()
        ax_part.scatter([px[i]] * pts.size, pts, color=COLOR_NEUTRAL, s=16, alpha=0.7)
    part_means = np.mean(raw_cube, axis=(1, 2))
    ax_part.plot(px, part_means, color=COLOR_PRIMARY, marker="o", markersize=4.5, linewidth=1.3, label="Part Mean")
    ax_part.set_xticks(px)
    ax_part.set_xticklabels([str(lbl) for lbl in part_labels], fontsize=7.5)
    ax_part.set_title("Measurement by Part", fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_part.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)

    # 3. R Chart by Operator (Middle-Left)
    ax_r = axes[1, 0]
    ax_r.set_facecolor("#FFFFFF")
    rc = grr_result["charts_by_operator"]["r_chart"]
    r_seq = np.concatenate([cell_ranges[:, j] for j in range(b)])
    rx = np.arange(1, r_seq.size + 1)
    ax_r.plot(rx, r_seq, color=COLOR_PRIMARY, marker="o", markersize=3.5, linewidth=1.1)
    ax_r.axhline(rc["r_bar"], color=COLOR_OK, linewidth=1.1, label=f"R-bar={rc['r_bar']:.4g}")
    ax_r.axhline(rc["ucl"], color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"UCL={rc['ucl']:.4g}")
    ax_r.axhline(rc["lcl"], color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"LCL={rc['lcl']:.4g}")
    for j in range(1, b):
        ax_r.axvline(j * a + 0.5, color=COLOR_NEUTRAL, linestyle=":", linewidth=1.0)
    ax_r.set_title("R Chart by Operator (Should Stay INSIDE Limits)", fontsize=9.2, fontweight="bold", color=COLOR_PRIMARY)
    ax_r.legend(loc="upper right", fontsize=7)
    ax_r.grid(True, linestyle=":", alpha=0.4, color=COLOR_NEUTRAL)

    # 4. Response by Operator (Middle-Right)
    ax_op = axes[1, 1]
    ax_op.set_facecolor("#FFFFFF")
    ox = np.arange(1, b + 1)
    op_means = np.mean(raw_cube, axis=(0, 2))
    for j in range(b):
        pts = raw_cube[:, j, :].ravel()
        ax_op.scatter([ox[j]] * pts.size, pts, color=COLOR_NEUTRAL, s=15, alpha=0.6)
    ax_op.plot(ox, op_means, color=COLOR_PRIMARY, marker="D", markersize=5, linewidth=1.4)
    ax_op.set_xticks(ox)
    ax_op.set_xticklabels([str(lbl) for lbl in op_labels], fontsize=8)
    ax_op.set_title("Measurement by Operator", fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_op.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)

    # 5. Xbar Chart by Operator (Bottom-Left — ANTI-TRAP highlighted!)
    ax_xb = axes[2, 0]
    ax_xb.set_facecolor("#FFFFFF")
    xc = grr_result["charts_by_operator"]["xbar_chart"]
    xb_seq = np.concatenate([cell_means[:, j] for j in range(b)])
    ax_xb.plot(rx, xb_seq, color=COLOR_PRIMARY, marker="o", markersize=3.5, linewidth=1.1)
    ax_xb.axhline(xc["x_double_bar"], color=COLOR_OK, linewidth=1.1, label=f"CL={xc['x_double_bar']:.4g}")
    ax_xb.axhline(xc["ucl"], color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"UCL={xc['ucl']:.4g}")
    ax_xb.axhline(xc["lcl"], color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"LCL={xc['lcl']:.4g}")
    for j in range(1, b):
        ax_xb.axvline(j * a + 0.5, color=COLOR_NEUTRAL, linestyle=":", linewidth=1.0)
    ax_xb.set_title(
        f"Xbar Chart by Operator ({xc['pct_outside_limits']:.1f}% Outside — Goal >= 50%!)",
        fontsize=9.2,
        fontweight="bold",
        color=COLOR_PRIMARY,
    )
    ax_xb.legend(loc="upper right", fontsize=7)
    ax_xb.grid(True, linestyle=":", alpha=0.4, color=COLOR_NEUTRAL)

    # 6. Part * Operator Interaction (Bottom-Right)
    ax_int = axes[2, 1]
    ax_int.set_facecolor("#FFFFFF")
    palette = [COLOR_PRIMARY, COLOR_ALERT, COLOR_OK, COLOR_SECONDARY, COLOR_WARN]
    for j, op_lbl in enumerate(op_labels):
        ax_int.plot(
            px,
            cell_means[:, j],
            marker="o",
            markersize=3.8,
            linewidth=1.2,
            color=palette[j % len(palette)],
            label=f"Op {op_lbl}",
        )
    ax_int.set_xticks(px)
    ax_int.set_xticklabels([str(lbl) for lbl in part_labels], fontsize=7.5)
    ax_int.set_title(
        f"Part * Operator Interaction (Pooled={grr_result['anova']['interaction_pooled']})",
        fontsize=9.5,
        fontweight="bold",
        color=COLOR_PRIMARY,
    )
    ax_int.legend(loc="best", fontsize=7)
    ax_int.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)

    _atomic_save_figure(fig, target_path, dpi=dpi)
    summary = (
        f"Minitab Crossed Gage R&R ANOVA ({a} Parts x {b} Operators): "
        f"%StudyVar={grr_sv:.2f}%, %Tol={grr_tol}, ndc={grr_result['ndc']}, "
        f"Xbar outside={xc['pct_outside_limits']:.1f}%."
    )
    return register_chart_in_case_log(
        png_path=target_path,
        chart_kind="MINITAB_GAGE_RR_ANOVA_SIXPACK",
        title="Minitab Crossed Gage R&R (ANOVA 6-Panel)",
        summary=summary,
        discipline=discipline,
        case=case,
        calc_id=calc_id,
        metrics_snapshot={
            "pct_study_var": grr_sv,
            "pct_tolerance": grr_tol,
            "pct_contribution": vc_tbl["total_gage_rr"]["pct_contribution"],
            "ndc": grr_result["ndc"],
            "xbar_pct_outside_limits": xc["pct_outside_limits"],
        },
    )


def msa_gage_rr_anova(
    parts: Sequence[Any],
    operators: Sequence[Any],
    measurements: Sequence[float],
    *,
    tolerance: float | None = None,
    lsl: float | None = None,
    usl: float | None = None,
    alpha_to_remove_interaction: float = 0.25,
    study_var_multiplier: float = 6.0,
    render_plot: bool = False,
    output_path: str | Path | None = None,
    case: dict[str, Any] | None = None,
    workspace_dir: str | Path | None = None,
    discipline: str = "D2",
) -> dict[str, Any]:
    """Run Minitab Crossed Gage R&R (2-Way Random-Effects ANOVA with alpha=0.25 interaction pooling)."""
    if not (len(parts) == len(operators) == len(measurements)) or len(measurements) < 4:
        raise ValueError("parts, operators, and measurements must have equal length >= 4")

    eff_tol = tolerance
    if eff_tol is None and lsl is not None and usl is not None:
        eff_tol = float(usl - lsl)
    if eff_tol is not None and eff_tol <= 0.0:
        raise ValueError(f"tolerance must be > 0 when provided, got {eff_tol}")

    y_all = np.asarray(measurements, dtype=float)
    if not np.all(np.isfinite(y_all)):
        raise ValueError("measurements contain NaN or Inf")

    part_labels = list(dict.fromkeys(parts))
    op_labels = list(dict.fromkeys(operators))
    a = len(part_labels)
    b = len(op_labels)
    if a < 2 or b < 2:
        raise ValueError(f"Crossed Gage R&R requires >= 2 parts and >= 2 operators, got {a} parts x {b} operators")

    p_idx = {lbl: i for i, lbl in enumerate(part_labels)}
    o_idx = {lbl: j for j, lbl in enumerate(op_labels)}
    buckets: list[list[list[float]]] = [[[] for _ in range(b)] for _ in range(a)]
    for p_v, o_v, m_v in zip(parts, operators, y_all):
        buckets[p_idx[p_v]][o_idx[o_v]].append(float(m_v))

    rep_counts = {len(buckets[i][j]) for i in range(a) for j in range(b)}
    if len(rep_counts) != 1 or 0 in rep_counts:
        raise ValueError(f"Balanced Crossed Gage R&R required; found replicate counts per cell: {sorted(rep_counts)}")
    r = next(iter(rep_counts))

    cube = np.asarray(buckets, dtype=float)  # shape (a, b, r)
    grand_mean = float(np.mean(cube))
    part_means = np.mean(cube, axis=(1, 2))  # (a,)
    op_means = np.mean(cube, axis=(0, 2))  # (b,)
    cell_means = np.mean(cube, axis=2)  # (a, b)
    cell_ranges = np.max(cube, axis=2) - np.min(cube, axis=2)  # (a, b)

    ss_part = float(b * r * np.sum((part_means - grand_mean) ** 2))
    df_part = a - 1
    ms_part = ss_part / df_part

    ss_op = float(a * r * np.sum((op_means - grand_mean) ** 2))
    df_op = b - 1
    ms_op = ss_op / df_op

    interaction_residual = cell_means - part_means[:, None] - op_means[None, :] + grand_mean
    ss_po = float(r * np.sum(interaction_residual ** 2))
    df_po = (a - 1) * (b - 1)
    ms_po = ss_po / df_po

    if r > 1:
        ss_rep = float(np.sum((cube - cell_means[:, :, None]) ** 2))
        df_rep = a * b * (r - 1)
        ms_rep = ss_rep / df_rep
        f_po = (ms_po / ms_rep) if ms_rep > 0 else float("inf")
        p_po = float(stats.f.sf(f_po, df_po, df_rep)) if math.isfinite(f_po) else 0.0
        pooled = bool(p_po > alpha_to_remove_interaction)
    else:
        ss_rep = 0.0
        df_rep = 0
        ms_rep = 0.0
        f_po = None
        p_po = None
        pooled = True

    if not pooled:
        f_part = (ms_part / ms_po) if ms_po > 0 else float("inf")
        p_part = float(stats.f.sf(f_part, df_part, df_po)) if math.isfinite(f_part) else 0.0
        f_op = (ms_op / ms_po) if ms_po > 0 else float("inf")
        p_op = float(stats.f.sf(f_op, df_op, df_po)) if math.isfinite(f_op) else 0.0

        var_rep = max(0.0, ms_rep)
        var_po = max(0.0, (ms_po - ms_rep) / float(r))
        var_op = max(0.0, (ms_op - ms_po) / float(a * r))
        var_part = max(0.0, (ms_part - ms_po) / float(b * r))
        df_err_used = df_rep
        ms_err_used = ms_rep
    else:
        ss_err_pool = ss_po + ss_rep
        df_err_pool = df_po + df_rep
        ms_err_pool = ss_err_pool / df_err_pool
        f_part = (ms_part / ms_err_pool) if ms_err_pool > 0 else float("inf")
        p_part = float(stats.f.sf(f_part, df_part, df_err_pool)) if math.isfinite(f_part) else 0.0
        f_op = (ms_op / ms_err_pool) if ms_err_pool > 0 else float("inf")
        p_op = float(stats.f.sf(f_op, df_op, df_err_pool)) if math.isfinite(f_op) else 0.0

        var_rep = max(0.0, ms_err_pool)
        var_po = 0.0
        var_op = max(0.0, (ms_op - ms_err_pool) / float(a * r))
        var_part = max(0.0, (ms_part - ms_err_pool) / float(b * r))
        df_err_used = df_err_pool
        ms_err_used = ms_err_pool

    var_reprod = var_op + var_po
    var_grr = var_rep + var_reprod
    var_total = var_grr + var_part

    def _vc_row(v: float) -> dict[str, float]:
        pct = (100.0 * v / var_total) if var_total > 0 else 0.0
        return {"var_comp": round(v, 7), "pct_contribution": round(pct, 2)}

    sigma_tot = math.sqrt(var_total)

    def _eval_row(v: float) -> dict[str, float | None]:
        sd = math.sqrt(max(0.0, v))
        sv = study_var_multiplier * sd
        pct_sv = (100.0 * sd / sigma_tot) if sigma_tot > 0 else 0.0
        pct_tol = round(100.0 * sv / eff_tol, 2) if eff_tol is not None else None
        return {
            "std_dev": round(sd, 6),
            "study_var": round(sv, 6),
            "pct_study_var": round(pct_sv, 2),
            "pct_tolerance": pct_tol,
        }

    sigma_part = math.sqrt(var_part)
    sigma_grr = math.sqrt(var_grr)
    if sigma_grr <= 1e-15:
        ndc = 999 if sigma_part > 0 else 1
    else:
        ndc = max(1, int(math.floor(1.41 * sigma_part / sigma_grr)))

    # Xbar and R charts by Operator (Minitab Gage R&R control limits use subgroup size r)
    if r >= 2:
        cst = get_minitab_constants(min(25, r))
        r_bar = float(np.mean(cell_ranges))
        ucl_r = cst["D4"] * r_bar
        lcl_r = cst["D3"] * r_bar
        a2_r = cst["A2"]
        ucl_xb = grand_mean + a2_r * r_bar
        lcl_xb = grand_mean - a2_r * r_bar
    else:
        # r == 1 fallback: estimate repeatability sigma from ANOVA pooled error
        r_bar = 0.0
        ucl_r = 0.0
        lcl_r = 0.0
        s_rep = math.sqrt(var_rep)
        ucl_xb = grand_mean + 3.0 * s_rep
        lcl_xb = grand_mean - 3.0 * s_rep

    xb_flat = cell_means.ravel()
    r_flat = cell_ranges.ravel()
    xb_out = int(np.sum((xb_flat > ucl_xb + 1e-12) | (xb_flat < lcl_xb - 1e-12)))
    xb_pct_out = round(100.0 * xb_out / float(xb_flat.size), 2)
    r_out = int(np.sum((r_flat > ucl_r + 1e-12) | ((lcl_r > 0.0) & (r_flat < lcl_r - 1e-12)))) if r >= 2 else 0

    result: dict[str, Any] = {
        "method": "MINITAB_CROSSED_GAGE_RR_ANOVA",
        "design": {
            "n_parts": a,
            "n_operators": b,
            "n_replicates": r,
            "n_total": int(y_all.size),
            "part_labels": part_labels,
            "operator_labels": op_labels,
            "tolerance": eff_tol,
            "study_var_multiplier": study_var_multiplier,
            "alpha_to_remove_interaction": alpha_to_remove_interaction,
        },
        "anova": {
            "interaction_p_initial": round(p_po, 5) if p_po is not None else None,
            "interaction_f_initial": round(f_po, 4) if (f_po is not None and math.isfinite(f_po)) else None,
            "interaction_pooled": pooled,
            "part": {"df": df_part, "ss": round(ss_part, 6), "ms": round(ms_part, 6), "f": round(f_part, 4) if math.isfinite(f_part) else None, "p": round(p_part, 5)},
            "operator": {"df": df_op, "ss": round(ss_op, 6), "ms": round(ms_op, 6), "f": round(f_op, 4) if math.isfinite(f_op) else None, "p": round(p_op, 5)},
            "part_operator_interaction": None if pooled else {"df": df_po, "ss": round(ss_po, 6), "ms": round(ms_po, 6), "f": round(f_po, 4) if (f_po is not None and math.isfinite(f_po)) else None, "p": round(p_po, 5) if p_po is not None else None},
            "repeatability_error": {"df": df_err_used, "ss": round(ss_po + ss_rep if pooled else ss_rep, 6), "ms": round(ms_err_used, 6)},
        },
        "variance_components": {
            "total_gage_rr": _vc_row(var_grr),
            "repeatability": _vc_row(var_rep),
            "reproducibility": _vc_row(var_reprod),
            "operator": _vc_row(var_op),
            "part_operator_interaction": _vc_row(var_po) if not pooled else {"var_comp": 0.0, "pct_contribution": 0.0, "pooled": True},
            "part_to_part": _vc_row(var_part),
            "total_variation": {"var_comp": round(var_total, 7), "pct_contribution": 100.0 if var_total > 0 else 0.0},
        },
        "gage_evaluation": {
            "total_gage_rr": _eval_row(var_grr),
            "repeatability": _eval_row(var_rep),
            "reproducibility": _eval_row(var_reprod),
            "operator": _eval_row(var_op),
            "part_operator_interaction": _eval_row(var_po) if not pooled else {"std_dev": 0.0, "study_var": 0.0, "pct_study_var": 0.0, "pct_tolerance": 0.0 if eff_tol else None},
            "part_to_part": _eval_row(var_part),
            "total_variation": _eval_row(var_total),
        },
        "ndc": ndc,
        "xbar_pct_outside_limits": xb_pct_out,
        "charts_by_operator": {
            "xbar_chart": {
                "x_double_bar": round(grand_mean, 6),
                "ucl": round(ucl_xb, 6),
                "lcl": round(lcl_xb, 6),
                "outside_count": xb_out,
                "total_points": int(xb_flat.size),
                "pct_outside_limits": xb_pct_out,
            },
            "r_chart": {
                "r_bar": round(r_bar, 6),
                "ucl": round(ucl_r, 6),
                "lcl": round(lcl_r, 6),
                "outside_count": r_out,
                "total_points": int(r_flat.size),
            },
        },
        "_cell_means_part_by_op": cell_means.tolist(),
        "_cell_ranges_part_by_op": cell_ranges.tolist(),
        "_raw_cube": cube.tolist(),
    }

    if render_plot or output_path is not None:
        chart_entry = render_gage_rr_sixpack_png(
            result,
            output_path=output_path,
            case=case,
            workspace_dir=workspace_dir,
            discipline=discipline,
        )
        result["chart_registration"] = chart_entry

    return result

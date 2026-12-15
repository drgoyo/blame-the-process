#!/usr/bin/env python3
"""Minitab-Style 6-Panel Capability Sixpack & Top-4 Distribution Identification Grid Renderer.

Uses headless `matplotlib` (`Figure`/`FigureCanvasAgg`) with the Engineering Slate design palette
(`#253746`, `#59788E`, `#A0AAB2`, `#F4F6F8`), saves PNG charts under
`/mnt/data/cases/<case_id>/charts/` (or explicit `output_path` / `workspace_dir`), computes SHA-256,
and registers `CALC-xxx` entries in `case['calculations_log']` with ready-to-embed Sheet 2
(`Attachments`) attachment descriptors.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import hashlib
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg", force=False)
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from spc_minitab_engine import _MINITAB_14_SPECS  # noqa: E402

COLOR_PRIMARY = "#253746"
COLOR_SECONDARY = "#59788E"
COLOR_NEUTRAL = "#A0AAB2"
COLOR_BG = "#F4F6F8"
COLOR_ALERT = "#C62828"
COLOR_OK = "#2E7D32"
COLOR_WARN = "#D9A404"

PROB_TICKS_PCT = [0.1, 1.0, 5.0, 10.0, 20.0, 30.0, 50.0, 70.0, 80.0, 90.0, 95.0, 99.0, 99.9]
PROB_TICKS_Z = [float(stats.norm.ppf(p / 100.0)) for p in PROB_TICKS_PCT]


def register_chart_in_case_log(
    *,
    png_path: Path,
    chart_kind: str,
    title: str,
    summary: str,
    discipline: str = "D4",
    case: dict[str, Any] | None = None,
    calc_id: str | None = None,
    metrics_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute SHA-256 of rendered PNG and register `CALC-xxx` in `case['calculations_log']`."""
    sha = hashlib.sha256(png_path.read_bytes()).hexdigest()
    log_list = case.setdefault("calculations_log", []) if isinstance(case, dict) else []
    if calc_id is None:
        existing_nums = []
        for item in log_list:
            if isinstance(item, dict) and str(item.get("calc_id", "")).startswith("CALC-"):
                tail = str(item["calc_id"]).split("CALC-", 1)[1]
                if tail.isdigit():
                    existing_nums.append(int(tail))
        next_num = (max(existing_nums) + 1) if existing_nums else 1
        calc_id = f"CALC-{next_num:03d}"

    sheet2_attachment = {
        "title": title,
        "discipline": discipline,
        "description": summary,
        "calc_id": calc_id,
        "image_path": str(png_path),
        "filename": png_path.name,
        "sha256": sha,
    }
    entry = {
        "calc_id": calc_id,
        "chart_kind": chart_kind,
        "title": title,
        "discipline": discipline,
        "summary": summary,
        "chart_path": str(png_path),
        "filename": png_path.name,
        "sha256": sha,
        "size_bytes": png_path.stat().st_size,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "metrics_snapshot": metrics_snapshot or {},
        "sheet2_attachment": sheet2_attachment,
    }
    if isinstance(case, dict):
        log_list.append(entry)
    return entry


MAX_INLINE_PNG_BYTES = 800 * 1024  # < 800 KiB inline PNG guarantee for LibreChat and multi-platform sandboxes


def _resolve_chart_output_path(
    *,
    prefix: str,
    output_path: str | Path | None,
    case: dict[str, Any] | None,
    workspace_dir: str | Path | None,
) -> tuple[Path, str]:
    existing_count = len(case.get("calculations_log", [])) if isinstance(case, dict) else 0
    calc_id = f"CALC-{existing_count + 1:03d}"
    raw_cid = str((case or {}).get("case_id") or "CASE").strip()
    safe_cid = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in raw_cid) or "CASE"
    safe_prefix = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in prefix) or "chart"

    if output_path is not None and not Path(output_path).is_dir():
        return Path(output_path), calc_id

    if output_path is not None and Path(output_path).is_dir():
        charts_dir = Path(output_path)
    elif workspace_dir is not None:
        charts_dir = Path(workspace_dir) / "charts"
    else:
        charts_dir = Path("/mnt/data/cases") / safe_cid / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    max_seq = 0
    for existing_p in charts_dir.glob(f"{safe_cid}_{safe_prefix}_v*_*.png"):
        stem_tail = existing_p.stem[len(f"{safe_cid}_{safe_prefix}_v") :]
        seq_part = stem_tail.split("_", 1)[0]
        if seq_part.isdigit():
            max_seq = max(max_seq, int(seq_part))
    next_seq = max_seq + 1
    sha8 = hashlib.sha256(f"{safe_cid}:{safe_prefix}:v{next_seq:02d}:{calc_id}".encode("utf-8")).hexdigest()[:8]
    return charts_dir / f"{safe_cid}_{safe_prefix}_v{next_seq:02d}_{sha8}.png", calc_id


def _atomic_save_figure(
    fig: Figure,
    target: Path,
    dpi: int = 160,
    max_bytes: int = MAX_INLINE_PNG_BYTES,
) -> int:
    """Atomically render PNG and automatically step down DPI (160 -> 120 -> 96 -> 72) if >= 800 KiB."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = target.with_name(f".{target.name}.tmp.{os.getpid()}.png")
    FigureCanvasAgg(fig)
    candidate_dpis = [int(dpi)]
    for step_dpi in (120, 96, 72, 60):
        if step_dpi < int(dpi):
            candidate_dpis.append(step_dpi)
    used_dpi = int(dpi)
    for try_dpi in candidate_dpis:
        used_dpi = try_dpi
        fig.savefig(str(tmp_p), dpi=try_dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
        if tmp_p.stat().st_size < max_bytes:
            break
    os.replace(tmp_p, target)
    return used_dpi


def _draw_control_chart_panel(ax: Any, chart_info: dict[str, Any], title: str) -> None:
    series = np.asarray(chart_info["series"], dtype=float)
    x_idx = np.arange(1, series.size + 1)
    cl = float(chart_info["center_line"])
    ucl = float(chart_info["ucl"])
    lcl = float(chart_info["lcl"])
    flagged = [int(i) for i in chart_info.get("flagged_point_indices", []) if 0 <= int(i) < series.size]
    labels_map = chart_info.get("point_test_labels", {})

    ax.set_facecolor("#FFFFFF")
    ax.plot(x_idx, series, color=COLOR_PRIMARY, linewidth=1.2, marker="o", markersize=3.8, zorder=3)
    ax.axhline(cl, color=COLOR_OK, linestyle="-", linewidth=1.1, label=f"CL={cl:.4g}")
    ax.axhline(ucl, color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"UCL={ucl:.4g}")
    ax.axhline(lcl, color=COLOR_ALERT, linestyle="--", linewidth=1.1, label=f"LCL={lcl:.4g}")

    if flagged:
        fx = x_idx[flagged]
        fy = series[flagged]
        ax.scatter(fx, fy, color=COLOR_ALERT, marker="s", s=38, zorder=5, label="Special Cause")
        for idx_pt in flagged[:12]:
            t_nums = ",".join(str(t) for t in labels_map.get(str(idx_pt), []))
            if t_nums:
                ax.annotate(
                    t_nums,
                    (x_idx[idx_pt], series[idx_pt]),
                    textcoords="offset points",
                    xytext=(3, 4),
                    fontsize=7,
                    color=COLOR_ALERT,
                    fontweight="bold",
                )

    ax.set_title(title, fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)
    ax.legend(loc="upper right", fontsize=7, framealpha=0.88)
    ax.tick_params(labelsize=7.5)


def _draw_probability_panel(
    ax: Any,
    x_data: np.ndarray,
    *,
    scipy_dist: Any,
    dist_params: tuple[float, ...],
    dist_label: str,
    ad_stat: float,
    p_val: float,
    extra_note: str = "",
) -> None:
    x_sorted = np.sort(np.asarray(x_data, dtype=float))
    n = x_sorted.size
    # Benard Median Rank P_i = (i - 0.3) / (n + 0.4) (Minitab default plotting position)
    p_emp = (np.arange(1, n + 1, dtype=float) - 0.3) / (float(n) + 0.4)
    z_emp = stats.norm.ppf(p_emp)

    ax.set_facecolor("#FFFFFF")
    ax.scatter(x_sorted, z_emp, color=COLOR_PRIMARY, s=16, alpha=0.85, zorder=4, label="Empirical (Median Rank)")

    p_grid = np.linspace(0.001, 0.999, 180)
    z_grid = stats.norm.ppf(p_grid)
    x_fit = scipy_dist.ppf(p_grid, *dist_params)
    finite_mask = np.isfinite(x_fit)
    x_fit = x_fit[finite_mask]
    z_grid = z_grid[finite_mask]
    p_grid = p_grid[finite_mask]

    ax.plot(x_fit, z_grid, color=COLOR_ALERT, linewidth=1.4, zorder=3, label="Fitted Line")

    # Approximate 95% confidence bands via order-statistic quantile delta method SE(x_p) = sqrt(p(1-p)/n) / f(x_p)
    pdf_vals = np.maximum(1e-12, scipy_dist.pdf(x_fit, *dist_params))
    se_xp = np.sqrt(p_grid * (1.0 - p_grid) / float(n)) / pdf_vals
    x_lo = x_fit - 1.95996 * se_xp
    x_hi = x_fit + 1.95996 * se_xp
    ax.plot(x_lo, z_grid, color=COLOR_SECONDARY, linestyle="--", linewidth=0.9, alpha=0.85, label="95% CI")
    ax.plot(x_hi, z_grid, color=COLOR_SECONDARY, linestyle="--", linewidth=0.9, alpha=0.85)

    ax.set_yticks(PROB_TICKS_Z)
    ax.set_yticklabels([f"{p:g}" for p in PROB_TICKS_PCT], fontsize=7)
    ax.set_ylim(stats.norm.ppf(0.0008), stats.norm.ppf(0.9992))
    ax.set_ylabel("Percent (%)", fontsize=8)
    ax.set_title(f"Probability Plot ({dist_label})", fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)
    ax.tick_params(axis="x", labelsize=7.5)

    p_str = "< 0.005" if p_val < 0.005 else f"{p_val:.3f}"
    box_txt = f"{dist_label}\nN = {n}\nAD = {ad_stat:.3f}\nP-Value = {p_str}"
    if extra_note:
        box_txt += f"\n{extra_note}"
    ax.text(
        0.03,
        0.96,
        box_txt,
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=7.3,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": COLOR_BG, "edgecolor": COLOR_SECONDARY, "alpha": 0.94},
    )


def render_capability_sixpack_png(
    cap_result: dict[str, Any],
    *,
    output_path: str | Path | None = None,
    case: dict[str, Any] | None = None,
    workspace_dir: str | Path | None = None,
    discipline: str = "D4",
    title_prefix: str = "Minitab Capability Sixpack",
    dpi: int = 160,
) -> dict[str, Any]:
    """Render 3x2 Minitab Capability Sixpack PNG and register as `CALC-xxx` in `calculations_log`."""
    target_path, calc_id = _resolve_chart_output_path(
        prefix="capability_sixpack",
        output_path=output_path,
        case=case,
        workspace_dir=workspace_dir,
    )

    mode = cap_result["mode"]
    flat = np.asarray(cap_result["_raw_flat"], dtype=float)
    subs = [np.asarray(g, dtype=float) for g in cap_result["_subgroups"]]
    specs = cap_result["specs"]
    use_transformed = mode in {"box_cox", "johnson"}
    lsl = specs.get("lsl_transformed") if use_transformed else specs.get("lsl")
    usl = specs.get("usl_transformed") if use_transformed else specs.get("usl")
    tgt = specs.get("target_transformed") if use_transformed else specs.get("target")

    charts = cap_result["control_charts"]
    loc_chart = charts["location_chart"]
    disp_chart = charts["dispersion_chart"]

    fig = Figure(figsize=(13.6, 8.8), dpi=dpi, facecolor=COLOR_BG)
    axes = fig.subplots(3, 2)
    fig.subplots_adjust(hspace=0.38, wspace=0.24, top=0.91, bottom=0.07, left=0.06, right=0.97)

    dist_disp = cap_result.get("distribution_label") or cap_result.get("distribution", "normal")
    fig.suptitle(
        f"{title_prefix} — Mode: {mode.upper()} ({dist_disp}) | N={cap_result['n_total']} | Stability: {cap_result['stability_status']}",
        fontsize=11.5,
        fontweight="bold",
        color=COLOR_PRIMARY,
    )

    # Panel 1 (Top-Left): I Chart or Xbar Chart
    loc_title = "I Chart (Individuals)" if loc_chart["chart_type"] == "I" else "Xbar Chart (Subgroup Means)"
    _draw_control_chart_panel(axes[0, 0], loc_chart, loc_title)

    # Panel 2 (Mid-Left): MR / R / S Chart
    disp_type = disp_chart["chart_type"]
    disp_title = {"MR": "Moving Range (MR) Chart", "R": "R Chart (Subgroup Ranges)", "S": "S Chart (Subgroup StdDev)"}.get(
        disp_type, f"{disp_type} Chart"
    )
    _draw_control_chart_panel(axes[1, 0], disp_chart, disp_title)

    # Panel 3 (Bottom-Left): Last 25 Subgroups / Observations
    ax_last = axes[2, 0]
    ax_last.set_facecolor("#FFFFFF")
    tail_subs = subs[-25:]
    start_idx = max(1, len(subs) - len(tail_subs) + 1)
    x_positions = list(range(start_idx, start_idx + len(tail_subs)))
    means_tail = []
    for xp, g in zip(x_positions, tail_subs):
        ax_last.scatter([xp] * g.size, g, color=COLOR_SECONDARY, s=18, alpha=0.75, zorder=3)
        means_tail.append(float(np.mean(g)))
    ax_last.plot(x_positions, means_tail, color=COLOR_PRIMARY, linewidth=1.2, marker="D", markersize=3.5, zorder=4, label="Mean")
    ax_last.axhline(float(loc_chart["center_line"]), color=COLOR_OK, linestyle=":", linewidth=1.0, label="CL")
    last_lbl = "Last 25 Observations" if cap_result["sigma"]["is_individuals"] else "Last 25 Subgroups"
    ax_last.set_title(last_lbl, fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_last.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)
    ax_last.tick_params(labelsize=7.5)

    # Panel 4 (Top-Right): Capability Histogram
    ax_hist = axes[0, 1]
    ax_hist.set_facecolor("#FFFFFF")
    bins = max(8, min(28, int(round(math.sqrt(flat.size) * 1.6))))
    ax_hist.hist(flat, bins=bins, density=True, color=COLOR_SECONDARY, alpha=0.45, edgecolor=COLOR_PRIMARY)

    x_lo = min(float(np.min(flat)), lsl if lsl is not None else float(np.min(flat)))
    x_hi = max(float(np.max(flat)), usl if usl is not None else float(np.max(flat)))
    pad = max(1e-6, 0.12 * (x_hi - x_lo))
    xg = np.linspace(x_lo - pad, x_hi + pad, 240)

    if mode == "nonnormal":
        d_key = cap_result["distribution"]
        spec_m = next(s for s in _MINITAB_14_SPECS if s["key"] == d_key)
        prm = cap_result["_fitted_params_tuple"]
        ax_hist.plot(xg, spec_m["dist"].pdf(xg, *prm), color=COLOR_PRIMARY, linewidth=1.6, label=f"Overall ({spec_m['label']})")
    else:
        mu = float(np.mean(flat))
        sw = float(cap_result["sigma"]["sigma_total_bw"] if mode == "between_within" else cap_result["sigma"]["sigma_within"])
        so = float(cap_result["sigma"]["sigma_overall"])
        ax_hist.plot(xg, stats.norm.pdf(xg, loc=mu, scale=max(1e-12, sw)), color=COLOR_ALERT, linestyle="--", linewidth=1.4, label="Within")
        ax_hist.plot(xg, stats.norm.pdf(xg, loc=mu, scale=max(1e-12, so)), color=COLOR_PRIMARY, linestyle="-", linewidth=1.6, label="Overall")

    if lsl is not None:
        ax_hist.axvline(lsl, color=COLOR_ALERT, linestyle="-.", linewidth=1.3, label=f"LSL={lsl:.4g}")
    if tgt is not None:
        ax_hist.axvline(tgt, color=COLOR_OK, linestyle="-", linewidth=1.2, label=f"Target={tgt:.4g}")
    if usl is not None:
        ax_hist.axvline(usl, color=COLOR_ALERT, linestyle="-.", linewidth=1.3, label=f"USL={usl:.4g}")
    ax_hist.set_title("Capability Histogram" + (" (Transformed Scale)" if use_transformed else ""), fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_hist.legend(loc="upper right", fontsize=7, framealpha=0.88)
    ax_hist.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)
    ax_hist.tick_params(labelsize=7.5)

    # Panel 5 (Mid-Right): Probability Plot with True Probability Y-Axis
    if mode == "nonnormal":
        d_key = cap_result["distribution"]
        spec_m = next(s for s in _MINITAB_14_SPECS if s["key"] == d_key)
        gof = cap_result["goodness_of_fit"]
        _draw_probability_panel(
            axes[1, 1],
            flat,
            scipy_dist=spec_m["dist"],
            dist_params=cap_result["_fitted_params_tuple"],
            dist_label=spec_m["label"],
            ad_stat=float(gof["ad_statistic"]),
            p_val=float(gof["p_value"]),
        )
    else:
        nt = cap_result["normality_test"]
        lbl_p = f"Normal ({mode})" if use_transformed else "Normal"
        _draw_probability_panel(
            axes[1, 1],
            flat,
            scipy_dist=stats.norm,
            dist_params=(float(np.mean(flat)), max(1e-12, float(np.std(flat, ddof=1)))),
            dist_label=lbl_p,
            ad_stat=float(nt["ad_statistic"]),
            p_val=float(nt["p_value"]),
        )

    # Panel 6 (Bottom-Right): Capability Plot (Within vs. Overall vs. Specs bars + KPI table)
    ax_cap = axes[2, 1]
    ax_cap.set_facecolor("#FFFFFF")
    bars_y = []
    bars_lbl = []
    bars_lo = []
    bars_hi = []
    bars_col = []

    if mode != "nonnormal":
        mu = float(np.mean(flat))
        sw = float(cap_result["sigma"]["sigma_total_bw"] if mode == "between_within" else cap_result["sigma"]["sigma_within"])
        so = float(cap_result["sigma"]["sigma_overall"])
        bars_y.extend([2, 1])
        bars_lbl.extend(["Within (+-3s)", "Overall (+-3s)"])
        bars_lo.extend([mu - 3.0 * sw, mu - 3.0 * so])
        bars_hi.extend([mu + 3.0 * sw, mu + 3.0 * so])
        bars_col.extend([COLOR_ALERT, COLOR_PRIMARY])
    else:
        q = cap_result["quantiles_iso_22514_2"]
        bars_y.append(1)
        bars_lbl.append("Overall (0.135..99.865%)")
        bars_lo.append(float(q["x_0_135_pct"]))
        bars_hi.append(float(q["x_99_865_pct"]))
        bars_col.append(COLOR_PRIMARY)

    if lsl is not None and usl is not None:
        bars_y.append(0)
        bars_lbl.append("Specs (LSL..USL)")
        bars_lo.append(float(lsl))
        bars_hi.append(float(usl))
        bars_col.append(COLOR_OK)

    for yv, lo_v, hi_v, col in zip(bars_y, bars_lo, bars_hi, bars_col):
        ax_cap.plot([lo_v, hi_v], [yv, yv], color=col, linewidth=4.5, solid_capstyle="round")
        ax_cap.scatter([lo_v, 0.5 * (lo_v + hi_v), hi_v], [yv, yv, yv], color=col, s=26, zorder=4)

    ax_cap.set_yticks(bars_y)
    ax_cap.set_yticklabels(bars_lbl, fontsize=7.8)
    ax_cap.set_ylim(-0.8, 2.8)
    ax_cap.set_title("Capability Plot & Summary Metrics", fontsize=9.5, fontweight="bold", color=COLOR_PRIMARY)
    ax_cap.grid(True, linestyle=":", alpha=0.45, color=COLOR_NEUTRAL)
    ax_cap.tick_params(axis="x", labelsize=7.5)

    w_m = cap_result["within"]
    o_m = cap_result["overall"]
    ppm_m = cap_result["ppm"]
    if mode == "nonnormal":
        z_m = o_m["z_score_method"]
        kpi_txt = (
            f"Overall (ISO .G): Pp={o_m['pp']} | Ppk={o_m['ppk']}\n"
            f"Overall (Z-Score): Ppk.Z={z_m['ppk_z']} | Z.Bench={o_m['z_bench']}\n"
            f"Within: Cp/Cpk = N/A (Nonnormal)\n"
            f"PPM Obs={ppm_m['observed']['total']} | Exp.Ov={ppm_m['expected_overall']['total']}"
        )
    else:
        kpi_txt = (
            f"Within:  Cp={w_m['cp']} | Cpk={w_m['cpk']} | Z={w_m['z_bench']}\n"
            f"Overall: Pp={o_m['pp']} | Ppk={o_m['ppk']} | Cpm={o_m['cpm']}\n"
            f"PPM Obs={ppm_m['observed']['total']} | Exp.W={ppm_m['expected_within']['total']} | Exp.O={ppm_m['expected_overall']['total']}"
        )
    ax_cap.text(
        0.02,
        0.96,
        kpi_txt,
        transform=ax_cap.transAxes,
        va="top",
        ha="left",
        fontsize=7.2,
        family="monospace",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": COLOR_BG, "edgecolor": COLOR_PRIMARY, "alpha": 0.94},
    )

    _atomic_save_figure(fig, target_path, dpi=dpi)

    summary = (
        f"Minitab Capability Sixpack ({mode}, {dist_disp}, N={cap_result['n_total']}): "
        f"Stability={cap_result['stability_status']}, Cpk={w_m['cpk']}, Ppk={o_m['ppk']}, "
        f"Expected Overall PPM={ppm_m['expected_overall']['total']}."
    )
    return register_chart_in_case_log(
        png_path=target_path,
        chart_kind="MINITAB_CAPABILITY_SIXPACK",
        title=f"{title_prefix} ({mode.upper()})",
        summary=summary,
        discipline=discipline,
        case=case,
        calc_id=calc_id,
        metrics_snapshot={
            "mode": mode,
            "distribution": dist_disp,
            "process_in_control": cap_result["process_in_control"],
            "cpk": w_m["cpk"],
            "ppk": o_m["ppk"],
            "ppm_expected_overall": ppm_m["expected_overall"]["total"],
        },
    )


def render_distribution_id_grid_png(
    dist_id_result: dict[str, Any],
    values: Sequence[float],
    *,
    output_path: str | Path | None = None,
    case: dict[str, Any] | None = None,
    workspace_dir: str | Path | None = None,
    discipline: str = "D4",
    dpi: int = 160,
) -> dict[str, Any]:
    """Render 2x2 Minitab Individual Distribution Identification Top-4 Probability Plot Grid PNG."""
    target_path, calc_id = _resolve_chart_output_path(
        prefix="distribution_id_grid",
        output_path=output_path,
        case=case,
        workspace_dir=workspace_dir,
    )
    x = np.asarray(values, dtype=float).ravel()

    # Select Normal + Top-3 ranked distinct parametric distributions (up to 4 panels)
    selected_keys: list[str] = []
    if dist_id_result["distributions"].get("normal", {}).get("status") == "OK":
        selected_keys.append("normal")
    for item in dist_id_result["ranking"]:
        dk = item["distribution"]
        if dk not in selected_keys and len(selected_keys) < 4:
            selected_keys.append(dk)

    fig = Figure(figsize=(11.6, 8.2), dpi=dpi, facecolor=COLOR_BG)
    axes = fig.subplots(2, 2).ravel()
    fig.subplots_adjust(hspace=0.32, wspace=0.24, top=0.90, bottom=0.08, left=0.07, right=0.97)
    fig.suptitle(
        f"Minitab Individual Distribution Identification (Top-4 Probability Plots) | Recommended: {dist_id_result['recommended_model']}",
        fontsize=11.0,
        fontweight="bold",
        color=COLOR_PRIMARY,
    )

    for idx, ax in enumerate(axes):
        if idx >= len(selected_keys):
            ax.set_visible(False)
            continue
        dk = selected_keys[idx]
        d_info = dist_id_result["distributions"][dk]
        spec_m = next(s for s in _MINITAB_14_SPECS if s["key"] == dk)
        raw_params = dist_id_result["fitted_params_raw"][dk]
        extra = f"LRT P = {d_info['lrt_p']:.3f}" if d_info.get("lrt_p") is not None else f"Method: {d_info['p_method']}"
        _draw_probability_panel(
            ax,
            x,
            scipy_dist=spec_m["dist"],
            dist_params=raw_params,
            dist_label=spec_m["label"],
            ad_stat=float(d_info["ad_statistic"]),
            p_val=float(d_info["p_value"]),
            extra_note=extra,
        )

    _atomic_save_figure(fig, target_path, dpi=dpi)
    summary = (
        f"Minitab Individual Distribution Identification (N={dist_id_result['n']}): "
        f"Recommended={dist_id_result['recommended_model']} ({dist_id_result['rationale']})"
    )
    return register_chart_in_case_log(
        png_path=target_path,
        chart_kind="MINITAB_DISTRIBUTION_ID_GRID",
        title="Minitab Individual Distribution Identification (Top-4)",
        summary=summary,
        discipline=discipline,
        case=case,
        calc_id=calc_id,
        metrics_snapshot={
            "n": dist_id_result["n"],
            "recommended_model": dist_id_result["recommended_model"],
            "top_ranked": dist_id_result["ranking"][:4],
        },
    )

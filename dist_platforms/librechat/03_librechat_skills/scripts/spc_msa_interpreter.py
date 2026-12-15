#!/usr/bin/env python3
"""Deterministic Minitab-Equivalent SPC Capability Sixpack & Gage R&R (ANOVA) Interpretation Engine.

Produces structured, audit-ready English JSON + 3-step Markdown engineering diagnoses aligned with:
- Industry-standard / Minitab Capability Sixpack (Normal, Box-Cox/Johnson, Between/Within, Nonnormal ISO .G & Z-Score .Z)
- AIAG-VDA SPC (July 2026) 4-Quadrant Assessment, `.G`/`.Z` + `Cwk` notation & 95% CI Lower-Bound Uncertainty Rule
- ISO 22514-2 Time-Dependent Distribution Models (`A1`, `A2`, `B`, `C1_C4`, `D`)
- All 8 Nelson Special-Cause Tests with Anti-Alert-Fatigue Default (`standard_rule1` vs. `diagnostic_hints[]`)
- Crossed 2-Way ANOVA Gage R&R & AIAG MSA 4th Ed. (including Xbar >= 50% outside-limits discrimination anti-trap)
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

from typing import Any


def interpret_capability_sixpack(
    cap_result: dict[str, Any],
    *,
    benchmark_cpk: float = 1.33,
    centering_gap_threshold: float = 0.125,
    between_subgroup_gap_threshold: float = 0.15,
) -> dict[str, Any]:
    """Generate deterministic 3-step Capability Sixpack diagnosis & 8D D4/D5/D6 shopfloor actions."""
    mode = str(cap_result["mode"])
    in_control = bool(cap_result["process_in_control"])
    charts = cap_result["control_charts"]
    loc_chart = charts["location_chart"]
    disp_chart = charts["dispersion_chart"]
    loc_in_ctrl = bool(loc_chart["process_in_control"])
    disp_in_ctrl = bool(disp_chart["process_in_control"])

    within = cap_result["within"]
    overall = cap_result["overall"]
    cis = cap_result.get("confidence_intervals_95") or {}
    ppm = cap_result["ppm"]

    cp = within.get("cp")
    cpk = within.get("cpk")
    pp = overall.get("pp")
    ppk = overall.get("ppk")
    cpm = overall.get("cpm")

    primary_index = cpk if (cpk is not None and mode != "nonnormal") else ppk
    overall_index = ppk if ppk is not None else primary_index
    capable = bool(primary_index is not None and overall_index is not None and min(primary_index, overall_index) >= benchmark_cpk)

    # 1. AIAG-VDA SPC (2026) 4-Quadrant Classification
    if in_control and capable:
        quadrant = "Q1_STABLE_CAPABLE"
        quadrant_summary = (
            f"Q1 (Stable & Capable): Process is in statistical control and meets the capability target >= {benchmark_cpk:.2f}."
        )
    elif (not in_control) and capable:
        quadrant = "Q2_UNSTABLE_CAPABLE"
        quadrant_summary = (
            f"Q2 (Unstable & Numerically Capable — PROVISIONAL_UNSTABLE_PROCESS): Capability indices >= {benchmark_cpk:.2f}, "
            "but control charts indicate special causes -> do NOT lift containment prematurely; eliminate special causes in D4."
        )
    elif in_control and (not capable):
        quadrant = "Q3_STABLE_INCAPABLE"
        quadrant_summary = (
            f"Q3 (Stable & Incapable): Process is predictable/stable, but fails target >= {benchmark_cpk:.2f} -> "
            "improve mean centering (Cp vs. Cpk) or reduce common-cause system spread."
        )
    else:
        quadrant = "Q4_UNSTABLE_INCAPABLE"
        quadrant_summary = (
            "Q4 (Unstable & Incapable — PROVISIONAL_UNSTABLE_PROCESS): Maintain D3 containment; "
            "eliminate special causes first to establish stability, then improve centering and spread."
        )

    findings: list[dict[str, str]] = []
    d4_d6_actions: list[str] = []

    # 2. Distribution & Normality Check (Step 1)
    if mode == "nonnormal":
        gof = cap_result["goodness_of_fit"]
        dist_plausible = bool(gof["plausible_0_05"])
        dist_summary = (
            f"Non-normal model '{cap_result.get('distribution_label', cap_result['distribution'])}': "
            f"AD={gof['ad_statistic']}, p={gof['p_value']} ({'plausible' if dist_plausible else 'WARNING: p <= 0.05, poor fit'})."
        )
        if not dist_plausible:
            findings.append(
                {
                    "code": "DISTRIBUTION_FIT_REJECTED",
                    "severity": "HIGH",
                    "detail": dist_summary,
                }
            )
            d4_d6_actions.append("Selected distribution fit rejected (p <= 0.05): inspect Individual Distribution ID or bimodal mixture (Test 8).")
    else:
        nt = cap_result["normality_test"]
        dist_plausible = bool(nt["plausible_0_05"])
        dist_summary = (
            f"Normality test ({mode}): AD={nt['ad_statistic']}, p={nt['p_value']} "
            f"({'normality plausible' if dist_plausible else 'WARNING: normality rejected (p <= 0.05)'})."
        )
        if not dist_plausible:
            findings.append(
                {
                    "code": "NORMALITY_REJECTED_USE_NONNORMAL_OR_TRANSFORM",
                    "severity": "HIGH",
                    "detail": "Anderson-Darling p <= 0.05: normal Cpk/PPM estimates can be biased -> run Individual Distribution ID or Box-Cox/Johnson.",
                }
            )
            d4_d6_actions.append(
                "Normality rejected (p <= 0.05): run identify_distribution_minitab() and switch to non-normal Sixpack (.G/.Z) or Box-Cox/Johnson."
            )

    # 3. Special-Cause Rules & Anti-Alert-Fatigue Profiles (Tests 1..8)
    diagnostic_hints: list[dict[str, Any]] = []
    for chart_label, c_obj in (
        ("Location Chart (" + loc_chart["chart_type"] + ")", loc_chart),
        ("Dispersion Chart (" + disp_chart["chart_type"] + ")", disp_chart),
    ):
        for v in c_obj.get("violated_tests", []):
            findings.append(
                {
                    "code": f"{c_obj['chart_type']}_TEST_{v['test_id']}_{v['diagnosis_code']}",
                    "severity": "HIGH",
                    "detail": f"{chart_label} — {v['rule']} at indices {v['indices']}: {v['shopfloor_meaning']}",
                }
            )
            d4_d6_actions.append(f"D4 ({chart_label}, Test {v['test_id']}): {v['d4_investigation_clue']}")
        for h in c_obj.get("diagnostic_hints", []):
            hint_entry = {
                "chart": chart_label,
                "chart_type": c_obj["chart_type"],
                "test_id": h["test_id"],
                "rule": h["rule"],
                "indices": h["indices"],
                "diagnosis_code": h["diagnosis_code"],
                "shopfloor_meaning": h["shopfloor_meaning"],
                "d4_investigation_clue": h["d4_investigation_clue"],
            }
            diagnostic_hints.append(hint_entry)
            findings.append(
                {
                    "code": f"{c_obj['chart_type']}_HINT_TEST_{h['test_id']}_{h['diagnosis_code']}",
                    "severity": "INFO_HINT",
                    "detail": (
                        f"Diagnostic hint (non-blocking under alarm_profile='{c_obj.get('alarm_profile', 'standard_rule1')}'): "
                        f"{chart_label} — {h['rule']} at indices {h['indices']}: {h['shopfloor_meaning']}"
                    ),
                }
            )

    # 4. Diagnostic Ratios: Centering, Between-Subgroup Drift, Off-Target Mean, 95% CI Lower Bound
    centering_issue = False
    if cp is not None and cpk is not None and cp > 0:
        rel_gap_w = (cp - cpk) / cp
        if rel_gap_w > centering_gap_threshold:
            centering_issue = True
            findings.append(
                {
                    "code": "CENTERING_PROBLEM_CP_GT_CPK",
                    "severity": "MEDIUM",
                    "detail": (
                        f"Centering offset: Cp ({cp:.3f}) exceeds Cpk ({cpk:.3f}) by {rel_gap_w * 100.0:.1f}%. "
                        "Inherent spread potential is markedly better than current mean alignment."
                    ),
                }
            )
            d4_d6_actions.append(
                f"Fastest D5 leverage (Centering): adjust process mean toward specification midpoint (lifts Cpk toward Cp={cp:.2f})."
            )
    elif pp is not None and ppk is not None and pp > 0:
        rel_gap_o = (pp - ppk) / pp
        if rel_gap_o > centering_gap_threshold:
            centering_issue = True
            findings.append(
                {
                    "code": "CENTERING_PROBLEM_PP_GT_PPK",
                    "severity": "MEDIUM",
                    "detail": f"Overall centering offset: Pp ({pp:.3f}) exceeds Ppk ({ppk:.3f}) by {rel_gap_o * 100.0:.1f}%.",
                }
            )
            d4_d6_actions.append("Adjust process location toward specification midpoint.")

    between_drift_issue = False
    if cpk is not None and ppk is not None and cpk > 0:
        rel_bw = (cpk - ppk) / cpk
        if rel_bw > between_subgroup_gap_threshold:
            between_drift_issue = True
            findings.append(
                {
                    "code": "HIGH_BETWEEN_SUBGROUP_VARIATION_CPK_GT_PPK",
                    "severity": "HIGH",
                    "detail": (
                        f"Pronounced between-subgroup variation/drift: Cpk ({cpk:.3f}) >> Ppk ({ppk:.3f}) "
                        f"(gap {rel_bw * 100.0:.1f}% > {between_subgroup_gap_threshold * 100.0:.0f}%)."
                    ),
                }
            )
            d4_d6_actions.append(
                "D4/D5 Between-Subgroup Variation: investigate batch-to-batch, setup, tooling wear, or cavity differences (mode='between_within')."
            )

    if cpm is not None and cpk is not None and cpk > 0 and (cpk - cpm) / cpk > 0.08:
        findings.append(
            {
                "code": "OFF_TARGET_MEAN_CPM_LT_CPK",
                "severity": "LOW",
                "detail": f"Target offset: Cpm ({cpm:.3f}) < Cpk ({cpk:.3f}) — process mean deviates from nominal target.",
            }
        )
        d4_d6_actions.append("Fine-tune process mean onto nominal target.")

    ci_obj = cis.get("cpk") or cis.get("ppk")
    ci_warning = False
    if isinstance(ci_obj, dict) and primary_index is not None:
        ci_lo = float(ci_obj["lower_95"])
        if primary_index >= benchmark_cpk and ci_lo < benchmark_cpk:
            ci_warning = True
            findings.append(
                {
                    "code": "SAMPLE_UNCERTAINTY_CI_LOWER_BELOW_BENCHMARK",
                    "severity": "MEDIUM",
                    "detail": (
                        f"Sampling uncertainty (AIAG-VDA 2026): point estimate ({primary_index:.3f}) >= {benchmark_cpk:.2f}, "
                        f"but 95% lower confidence bound ({ci_lo:.3f}) remains below {benchmark_cpk:.2f}."
                    ),
                }
            )
            d4_d6_actions.append(
                f"Increase D6 sample size (AIAG-VDA guideline n >= 125 across >= 25 subgroups) to secure 95% CI lower bound >= {benchmark_cpk:.2f}."
            )

    # 5. ISO 22514-2 Time-Dependent Distribution Model Classification
    if not disp_in_ctrl:
        iso_model = "D" if (not loc_in_ctrl or not dist_plausible) else "B"
    elif (not loc_in_ctrl) or between_drift_issue:
        iso_model = "C1_C4"
    elif mode == "normal" and dist_plausible:
        iso_model = "A1"
    else:
        iso_model = "A2"

    iso_descriptions = {
        "A1": "ISO 22514-2 Model A1 (time-stable, normal -> Cpk ~ Ppk reliable).",
        "A2": "ISO 22514-2 Model A2 (time-stable, non-normal -> ISO quantile .G / Z-Score .Z or transformation governs).",
        "B": "ISO 22514-2 Model B (constant location, unstable dispersion -> resolve R/S chart spread cause first).",
        "C1_C4": "ISO 22514-2 Model C1-C4 (time-dependent location drift/shift -> Cpk >> Ppk, Between/Within control needed).",
        "D": "ISO 22514-2 Model D (both location and dispersion unstable -> out of control, indices provisional).",
    }

    if not d4_d6_actions:
        d4_d6_actions.append("Process is stable and capable (Q1): sustain ongoing SPC monitoring in the D7 Control Plan.")

    obs_ppm = ppm["observed"]["total"]
    exp_ov_ppm = ppm["expected_overall"]["total"]
    exp_w_ppm = ppm["expected_within"]["total"] if ppm.get("expected_within") else None

    cwk_val = within.get("cwk", cpk)
    if mode == "nonnormal":
        iso_q = overall.get("iso_quantile_method") or {}
        zs_q = overall.get("z_score_method") or {}
        aiag_vda_2026_view = {
            "primary_focus": "OVERALL_VARIATION",
            "method_suffix_primary": ".G",
            "pp_g": iso_q.get("pp_g", pp),
            "ppk_g": iso_q.get("ppk_g", ppk),
            "pp_z": zs_q.get("pp_z"),
            "ppk_z": zs_q.get("ppk_z"),
            "cwk": None,
            "alarm_profile": cap_result.get("alarm_profile", loc_chart.get("alarm_profile", "standard_rule1")),
        }
        vda2026_line = (
            f"4. **AIAG-VDA SPC (July 2026) View:** Overall focus `Pp.G={aiag_vda_2026_view['pp_g']}` / "
            f"`Ppk.G={aiag_vda_2026_view['ppk_g']}` (ISO 22514-2 Quantile) | `Pp.Z={aiag_vda_2026_view['pp_z']}` / "
            f"`Ppk.Z={aiag_vda_2026_view['ppk_z']}` (Z-Score) | `Cwk=N/A` | Alarm profile `{aiag_vda_2026_view['alarm_profile']}`"
        )
    else:
        aiag_vda_2026_view = {
            "primary_focus": "OVERALL_VARIATION",
            "method_suffix_primary": ".Z (Normal/Transformed)",
            "pp_overall": pp,
            "ppk_overall": ppk,
            "cwk": cwk_val,
            "alarm_profile": cap_result.get("alarm_profile", loc_chart.get("alarm_profile", "standard_rule1")),
        }
        vda2026_line = (
            f"4. **AIAG-VDA SPC (July 2026) View:** Overall focus `Pp={pp if pp is not None else 'N/A'}` / "
            f"`Ppk={ppk}` | Internal short-term/centering diagnostic `Cwk={cwk_val if cwk_val is not None else 'N/A'}` (`= Cpk`) | "
            f"Alarm profile `{aiag_vda_2026_view['alarm_profile']}` ({len(diagnostic_hints)} non-blocking diagnostic hints)"
        )

    md_lines = [
        f"### Capability Sixpack — 3-Step Engineering Diagnosis (`{quadrant}`)",
        f"1. **Step 1 — Stability & Distribution Fit:** Status `{cap_result['stability_status']}` | {dist_summary} | `{iso_descriptions[iso_model]}`",
        f"2. **Step 2 — Observed Performance & PPM:** `Observed PPM = {obs_ppm}` | `Expected Within PPM = {exp_w_ppm if exp_w_ppm is not None else 'N/A'}` | `Expected Overall PPM = {exp_ov_ppm}`",
        f"3. **Step 3 — Indices & 4-Quadrant Verdict (Benchmark `{benchmark_cpk:.2f}`):** `Cp={cp if cp is not None else 'N/A'}` | `Cpk={cpk if cpk is not None else 'N/A'}` | `Pp={pp if pp is not None else 'N/A'}` | `Ppk={ppk}` | `Cpm={cpm if cpm is not None else 'N/A'}` -> {quadrant_summary}",
        vda2026_line,
        "",
        "**Recommended 8D Shopfloor Actions (D4 / D5 / D6):**",
    ]
    for act in d4_d6_actions:
        md_lines.append(f"- {act}")

    return {
        "quadrant": quadrant,
        "quadrant_summary": quadrant_summary,
        "benchmark_cpk": benchmark_cpk,
        "process_in_control": in_control,
        "distribution_plausible": dist_plausible,
        "centering_issue": centering_issue,
        "between_subgroup_drift_issue": between_drift_issue,
        "ci_lower_below_benchmark_warning": ci_warning,
        "suspected_iso_22514_2_model": iso_model,
        "iso_22514_2_description": iso_descriptions[iso_model],
        "aiag_vda_2026_view": aiag_vda_2026_view,
        "diagnostic_hints": diagnostic_hints,
        "findings": findings,
        "d4_d6_actions": d4_d6_actions,
        "rendered_markdown": "\n".join(md_lines),
    }


def _classify_aiag_pct(val: float | None) -> str | None:
    if val is None:
        return None
    if val < 10.0:
        return "OK_CAPABLE"
    if val <= 30.0:
        return "CONDITIONAL"
    return "NOK_NOT_CAPABLE"


def interpret_gage_rr_anova(grr_result: dict[str, Any]) -> dict[str, Any]:
    """Generate deterministic 3-step Crossed Gage R&R (ANOVA) & AIAG MSA 4th Ed. diagnosis."""
    anova = grr_result["anova"]
    vc = grr_result["variance_components"]
    ge = grr_result["gage_evaluation"]
    ndc = int(grr_result["ndc"])
    xb_pct = float(grr_result["xbar_pct_outside_limits"])
    r_out = int(grr_result["charts_by_operator"]["r_chart"]["outside_count"])

    pct_sv = float(ge["total_gage_rr"]["pct_study_var"])
    pct_tol = ge["total_gage_rr"]["pct_tolerance"]
    pct_tol_f = float(pct_tol) if pct_tol is not None else None
    pct_contrib = float(vc["total_gage_rr"]["pct_contribution"])

    sv_rating = _classify_aiag_pct(pct_sv) or "NOK_NOT_CAPABLE"
    tol_rating = _classify_aiag_pct(pct_tol_f)
    if pct_contrib < 1.0:
        contrib_rating = "OK_CAPABLE"
    elif pct_contrib <= 9.0:
        contrib_rating = "CONDITIONAL"
    else:
        contrib_rating = "NOK_NOT_CAPABLE"

    if ndc >= 5:
        ndc_rating = "OK_CAPABLE"
    elif ndc == 4:
        ndc_rating = "BORDERLINE_CONDITIONAL"
    else:
        ndc_rating = "NOK_NOT_CAPABLE"

    primary_pct_rating = tol_rating if tol_rating is not None else sv_rating
    if primary_pct_rating == "NOK_NOT_CAPABLE" or sv_rating == "NOK_NOT_CAPABLE" or ndc < 4:
        overall_verdict = (
            "SORTING_ONLY_CONDITIONAL_SPC_NOK"
            if (tol_rating in {"OK_CAPABLE", "CONDITIONAL"} and sv_rating == "NOK_NOT_CAPABLE")
            else "NOK_NOT_CAPABLE"
        )
    elif primary_pct_rating == "OK_CAPABLE" and sv_rating == "OK_CAPABLE" and ndc >= 5 and r_out == 0:
        overall_verdict = "OK_CAPABLE"
    else:
        overall_verdict = "CONDITIONAL"

    rep_vc = float(vc["repeatability"]["var_comp"])
    reprod_vc = float(vc["reproducibility"]["var_comp"])
    po_info = anova.get("part_operator_interaction")
    interaction_sig = bool((not anova["interaction_pooled"]) and po_info and float(po_info.get("p", 1.0)) <= 0.05)

    actions: list[str] = []
    if interaction_sig:
        dominant_source = "PART_OPERATOR_INTERACTION_SIGNIFICANT"
        actions.append(
            "Significant Part*Operator interaction (p <= 0.05): appraisers measure distinct part geometries inconsistently -> "
            "add positive geometric locating stop / Poka-Yoke nest on the test fixture."
        )
    elif rep_vc >= reprod_vc:
        dominant_source = "REPEATABILITY_EQUIPMENT_DOMINANT"
        if overall_verdict != "OK_CAPABLE":
            actions.append(
                "Repeatability (EV) > Reproducibility (AV): inspect gauge resolution (<= 5% tolerance), clamping force, "
                "sensor wear, calibration, and shopfloor vibration."
            )
    else:
        dominant_source = "REPRODUCIBILITY_OPERATOR_DOMINANT"
        if overall_verdict != "OK_CAPABLE":
            actions.append(
                "Reproducibility (AV) > Repeatability (EV): standardize measurement point marking, fixture seating procedure, "
                "and cross-appraiser alignment against systematic bias."
            )

    # Anti-Trap: Xbar Chart by Operator MUST have >= 50% of points OUTSIDE control limits!
    if xb_pct >= 50.0:
        xbar_status = "ADEQUATE_PART_DISCRIMINATION"
        xbar_explanation = (
            f"POSITIVE FINDING (Xbar Anti-Trap): {xb_pct:.1f}% (>= 50%) of part averages fall OUTSIDE "
            "Repeatability limits -> the gauge clearly discriminates part-to-part variation above noise."
        )
    else:
        xbar_status = "INSUFFICIENT_PART_DISCRIMINATION_WARNING"
        xbar_explanation = (
            f"WARNING (Xbar Anti-Trap): Only {xb_pct:.1f}% (< 50%) of points fall outside UCL/LCL -> "
            "measurement noise masks part-to-part variation (low signal-to-noise ratio / ndc)."
        )
        actions.append(
            "Xbar chart < 50% outside limits: verify whether sample parts span true production spread or upgrade gauge precision."
        )

    if r_out > 0:
        r_status = "INCONSISTENT_REPEATABILITY_WARNING"
        actions.append(
            f"R chart shows {r_out} point(s) outside UCL/LCL: check inconsistent within-part repeatability."
        )
    else:
        r_status = "CONSISTENT_REPEATABILITY_OK"

    if not actions:
        actions.append("Measurement system is capable (AIAG MSA / Crossed ANOVA): approved for D2/D4 process analysis and D3/D6 verification.")

    md_lines = [
        f"### Crossed Gage R&R (ANOVA) — 3-Step Engineering Diagnosis (`{overall_verdict}`)",
        f"1. **Step 1 — ANOVA & Pooling:** `Part p={anova['part']['p']}` | `Operator p={anova['operator']['p']}` | "
        f"`Interaction initial p={anova['interaction_p_initial']}` (`Pooled={anova['interaction_pooled']}`)",
        f"2. **Step 2 — AIAG / Minitab Metrics:** `%StudyVar={pct_sv:.2f}%` (`{sv_rating}`) | "
        f"`%Tolerance={f'{pct_tol_f:.2f}%' if pct_tol_f is not None else 'N/A'}` (`{tol_rating or 'N/A'}`) | "
        f"`%Contribution={pct_contrib:.2f}%` (`{contrib_rating}`) | `ndc={ndc}` (`{ndc_rating}`)",
        f"3. **Step 3 — Root Source & Xbar Anti-Trap:** Dominant source: `{dominant_source}` | R chart: `{r_status}` | {xbar_explanation}",
        "",
        "**Recommended 8D Metrology Actions (D2 / D3 / D4):**",
    ]
    for act in actions:
        md_lines.append(f"- {act}")

    return {
        "overall_verdict": overall_verdict,
        "ratings": {
            "pct_study_var": sv_rating,
            "pct_tolerance": tol_rating,
            "pct_contribution": contrib_rating,
            "ndc": ndc_rating,
        },
        "dominant_error_source": dominant_source,
        "interaction_significant": interaction_sig,
        "xbar_discrimination_check": {
            "pct_outside_limits": xb_pct,
            "status": xbar_status,
            "explanation": xbar_explanation,
        },
        "r_chart_consistency_status": r_status,
        "recommended_actions": actions,
        "rendered_markdown": "\n".join(md_lines),
    }

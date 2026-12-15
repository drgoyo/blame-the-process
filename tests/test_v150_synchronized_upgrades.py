"""Comprehensive Test Suite for All v1.2.1 -> v1.5.0 Synchronized Architectural Upgrades.

Covers:
1. 4-Level Complaint Escalation Matrix (Level 0..4, PROVISIONAL_MISSING_INPUTS corridor, PSCR, Level 3/4 9-field email, Level 4 SEND EMAIL WITHOUT ATTACHMENTS).
2. Minitab-Equivalent SPC 2026 & Crossed 2-Way ANOVA Gage R&R (14-dist MLE, 3P degenerate boundary guard, Box-Cox/Johnson, ddof=1, anti-alert-fatigue default standard_rule1, .G/.Z/Cwk dual view, < 800 KiB _v01_<sha8>.png Sixpack & Gage R&R charts, Xbar >= 50% outside anti-trap).
3. Skill #11 Customer SQE Wording & Audit Shield (SQE rejection & AI-cliche stripping, honesty-bound Systemic Reframing, SOFT_NUDGE_UNLINKED_REF vs. BLOCKED_UNVERIFIED_CLAIM, zero policing vocabulary, Clock-1 interim frame with REJECTED_BY_DATA).
4. Causal Proof & Partner Coaching (claim_type SOURCE_STATEMENT vs. OBSERVATION, Fishbone FB = Y strictly on CONFIRMED_BY_TEST, verbal test partner bridge, 15-min shopfloor co-creation tests, local < 800 KiB Matplotlib Fishbone PNG fallback, 3-Step Context Understanding Gate, multimodal subagent handoff sanitizer).
5. Pure 2-Sheet English .xlsx Export + Separate Case_Backup_Handoff.md & Lossless / Emergency .xlsx Rehydration (dynamic anchor check, D6_PROPOSED_ACTION_LOCK, > 900-char Sheet-2 unabridged overflow, formula-injection neutralization, customer_excel_pure == True).

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import openpyxl
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "dist_librechat" / "03_librechat_skills" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_8d_report  # noqa: E402
import capability_sixpack_plot  # noqa: E402
import case_kb_manager  # noqa: E402
import escalation_evaluator  # noqa: E402
import export_8d_suite  # noqa: E402
import mermaid_8d  # noqa: E402
import msa_anova  # noqa: E402
import rca_validator  # noqa: E402
import spc_minitab_engine  # noqa: E402
import spc_msa_interpreter  # noqa: E402
import wording_audit_shield  # noqa: E402


def test_four_level_escalation_matrix_and_level4_no_attachments() -> None:
    master = case_kb_manager.create_empty_case("ESC-4L-01", "Actuator Force Drop")

    # 1. Missing internal A/B -> PROVISIONAL_MISSING_INPUTS with exact mathematical corridor
    prov = escalation_evaluator.evaluate_escalation(
        master,
        {"customer_perception": 3, "effect_of_failure": 1, "occurrence_a": None, "detection_b": None},
        pass_id="PASS_D0",
    )
    assert prov["severity"] == 3
    assert prov["evaluation_status"] == "PROVISIONAL_MISSING_INPUTS"
    assert prov["provisional_level_min"] == 2
    assert prov["provisional_level_max"] == 3

    # 2. Full lookup: Perception=3, Effect=1 -> Sev=3; A=2, B=3 -> A&B=2; End-Rating(A&B=2, Sev=3) -> Level 3 (attachments allowed)
    lvl3 = escalation_evaluator.evaluate_escalation(
        master,
        {"customer_perception": 3, "effect_of_failure": 1, "occurrence_a": 2, "detection_b": 3},
        pass_id="PASS_D2",
    )
    assert lvl3["ab_rating"] == 2
    assert lvl3["escalation_level"] == 3
    assert lvl3["email_draft_required"] is True
    assert lvl3["attachments_allowed"] is True
    assert lvl3["email_draft"] is not None

    # 3. Critical safety/line-stop: Perception=4, Effect=4 -> Sev=4; A=3, B=3 -> A&B=3 -> Level 4 (SEND EMAIL WITHOUT ATTACHMENTS!)
    lvl4 = escalation_evaluator.evaluate_escalation(
        master,
        {
            "customer_perception": 4,
            "effect_of_failure": 4,
            "occurrence_a": 3,
            "detection_b": 3,
            "pscr_safety_flag": True,
        },
        pass_id="PASS_D3",
    )
    assert lvl4["escalation_level"] == 4
    assert lvl4["attachments_allowed"] is False
    assert lvl4["pscr_required"] is True
    assert "WITHOUT ATTACHMENTS" in lvl4["rendered_markdown"].upper()
    assert lvl4["human_confirmation_required"] is True


def test_minitab_14dist_3p_guard_rule1_sixpack_and_crossed_gage_rr(tmp_path: Path) -> None:
    rng = np.random.default_rng(42)

    # 1. Near-degenerate data with clustered minimum -> 3P boundary guard prevents NaN/Inf capability explosion
    deg_data = np.concatenate([np.full(12, 10.0), 10.0 + rng.exponential(scale=0.35, size=38)])
    dist_id = spc_minitab_engine.identify_distribution_minitab(deg_data, usl=12.5, bootstrap_b=120, seed=42)
    assert len(dist_id["ranking"]) >= 10
    assert dist_id["recommended_model"] is not None
    for row in dist_id["ranking"]:
        if row.get("ppk_equiv") is not None:
            assert np.isfinite(row["ppk_equiv"])

    # 2. Anti-alert-fatigue default standard_rule1 vs full_nelson_8 on mild shift/run within +/- 3 sigma
    base_stream = np.array([10.00 + 0.012 * ((-1) ** i) + (0.018 if 10 <= i < 20 else -0.004) for i in range(40)])
    sp_default = spc_minitab_engine.compute_capability_minitab(base_stream, lsl=9.80, usl=10.20)
    sp_all8 = spc_minitab_engine.compute_capability_minitab(
        base_stream, lsl=9.80, usl=10.20, alarm_profile="full_nelson_8"
    )
    assert sp_default["alarm_profile"] == "standard_rule1"
    assert sp_default["process_in_control"] is True
    assert len(sp_default["diagnostic_hints"]) >= 1
    assert sp_all8["process_in_control"] is False

    # 3. 2026 harmonized interpretation (.G / .Z & Cwk) + < 800 KiB _v01_<sha8>.png Sixpack plot
    interp = spc_msa_interpreter.interpret_capability_sixpack(sp_default)
    assert "aiag_vda_2026_view" in interp
    assert (
        interp["aiag_vda_2026_view"].get("cwk_within_centering") is not None
        or "cwk" in str(interp["aiag_vda_2026_view"]).lower()
    )

    sixpack_meta = capability_sixpack_plot.render_capability_sixpack_png(
        sp_default, workspace_dir=tmp_path
    )
    sixpack_p = Path(sixpack_meta["chart_path"])
    assert sixpack_p.is_file()
    assert "_v01_" in sixpack_p.name
    assert sixpack_p.stat().st_size <= 800 * 1024

    # 4. Crossed 2-Way ANOVA Gage R&R (10 parts x 3 operators x 2 trials) + Xbar discrimination anti-trap
    parts: list[str] = []
    ops: list[str] = []
    vals: list[float] = []
    part_means = np.linspace(19.6, 20.4, 10)
    for p_idx, pm in enumerate(part_means, start=1):
        for op in ("OpA", "OpB", "OpC"):
            for rep in range(2):
                parts.append(f"P{p_idx:02d}")
                ops.append(op)
                vals.append(float(pm + (0.008 if rep == 0 else -0.008)))

    grr = msa_anova.msa_gage_rr_anova(parts, ops, vals, tolerance=2.0)
    assert grr["ndc"] >= 5
    assert grr["xbar_pct_outside_limits"] >= 50.0
    grr_interp = spc_msa_interpreter.interpret_gage_rr_anova(grr)
    assert grr_interp["overall_verdict"] == "OK_CAPABLE"
    assert "OUTSIDE" in str(grr_interp["xbar_discrimination_check"]).upper() or "PASS" in str(grr_interp["xbar_discrimination_check"]).upper()

    grr_plot = msa_anova.render_gage_rr_sixpack_png(grr, workspace_dir=tmp_path)
    grr_p = Path(grr_plot["chart_path"])
    assert grr_p.is_file()
    assert grr_p.stat().st_size <= 800 * 1024


def test_customer_wording_shield_soft_nudge_and_clock1_interim() -> None:
    master = case_kb_manager.create_empty_case("WORD-01", "Connector Latch Claim")
    ev1 = case_kb_manager.register_evidence(
        master, summary="Sorted 1,200 pcs at warehouse; 8 NOK quarantined.", claim_type="OBSERVATION"
    )
    ev_counter = case_kb_manager.register_evidence(
        master, summary="Hardness 44 HRC within 42-46 HRC spec across 15 parts.", claim_type="OBSERVATION"
    )
    case_kb_manager.register_d4_cause(
        master,
        leg="RCO",
        branch="Material",
        cause="Raw material hardness drop",
        status="REJECTED_BY_DATA",
        refuting_evidence_refs=[ev_counter["ev_id"]],
    )
    case_kb_manager.register_d4_cause(
        master,
        leg="RCO",
        branch="Method",
        cause="Symmetric fixture nest allowed 180-degree misload",
        status="REVIEW",
        test_evidence_refs=[ev1["ev_id"]],
    )

    # QE provides own reference 'Annex 3' -> must NOT be blocked; must emit SOFT_NUDGE_UNLINKED_REF + zero policing words
    draft = (
        "In this report, the isolated incident was caused by operator error because the worker forgot the check "
        "(see Annex 3). Parts will be sorted tomorrow and operators received retraining."
    )
    scan = wording_audit_shield.scan_customer_draft(
        draft,
        discipline="D4",
        case_kb=master,
        user_provided_refs=["Annex 3"],
    )
    assert "BLOCKED_UNVERIFIED_CLAIM" not in str(scan["findings"])
    assert "SOFT_NUDGE_UNLINKED_REF" in str(scan["findings"]) or "SOFT_NUDGE" in str(scan["sqe_shield_notes"])
    assert len(scan["findings"]) >= 3
    for police_word in ("FORBIDDEN", "ILLEGAL", "VIOLATION"):
        assert police_word not in " ".join(scan["sqe_shield_notes"]).upper()

    # AI-invented unlinked ref / unverified claim NOT in case_kb and NOT in user_provided_refs -> BLOCKED_UNVERIFIED_CLAIM
    bad_scan = wording_audit_shield.scan_customer_draft(
        "See Annex 99 and Metallography Report LAB-9999 proving 100% permanent elimination.",
        discipline="D6",
        case_kb=master,
        user_provided_refs=[],
    )
    assert "BLOCKED_UNVERIFIED_CLAIM" in str(bad_scan["findings"]) or bad_scan["readiness_status"] == "BLOCKED_UNVERIFIED_CLAIM"

    # Clock-1 interim frame automatically surfaces REJECTED_BY_DATA excluded hypotheses
    interim = wording_audit_shield.build_clock1_interim_frame(master)
    assert "Raw material hardness drop" in interim["rendered_text"]


def test_causal_fb_mapping_verbal_bridge_context_gate_and_subagent_sanitizer(tmp_path: Path) -> None:
    master = case_kb_manager.create_empty_case("CAUSAL-01", "Seal Groove Leak")
    ev_stmt = case_kb_manager.register_evidence(
        master,
        summary="Supplier email claims burr caused groove scratch.",
        claim_type="SOURCE_STATEMENT",
    )
    assert ev_stmt["claim_type"] == "SOURCE_STATEMENT"

    # CONFIRMED_BY_TEST without test_evidence_refs MUST raise ValueError
    with pytest.raises(ValueError):
        case_kb_manager.register_d4_cause(
            master,
            leg="RCO",
            branch="Machine",
            cause="Tool wear > 0.12 mm",
            status="CONFIRMED_BY_TEST",
            test_evidence_refs=[],
        )

    ev_test = case_kb_manager.register_evidence(
        master,
        summary="Switch-on/off trial reproduced leak at 0.14 mm wear and eliminated leak at 0.02 mm.",
        claim_type="OBSERVATION",
    )
    c_ver = case_kb_manager.register_d4_cause(
        master, leg="RCE", branch="Measurement", cause="Camera threshold set too wide", status="VERIFIED"
    )
    c_conf = case_kb_manager.register_d4_cause(
        master,
        leg="RCO",
        branch="Machine",
        cause="Tool wear > 0.12 mm",
        status="CONFIRMED_BY_TEST",
        test_evidence_refs=[ev_test["ev_id"]],
    )
    c_rej = case_kb_manager.register_d4_cause(
        master, leg="RCO", branch="Milieu", cause="Ambient humidity shift", status="REJECTED_BY_DATA", refuting_evidence_refs=[ev_test["ev_id"]]
    )

    assert rca_validator.map_cause_to_fb_check(c_ver["status"], c_ver.get("test_evidence_refs")) == "?"
    assert rca_validator.map_cause_to_fb_check(c_conf["status"], c_conf.get("test_evidence_refs")) == "Y"
    assert rca_validator.map_cause_to_fb_check(c_rej["status"], c_rej.get("test_evidence_refs"), c_rej.get("refuting_evidence_refs")) == "N"

    bridge = rca_validator.build_verbal_test_partner_bridge(
        "Tool wear > 0.12 mm", "Ran 20 parts on Line 2 with new shim, 0 leaks"
    )
    assert len(bridge["options"]) == 2
    assert "shopfloor" in bridge["partner_message"].lower()

    cocreate = rca_validator.build_d4_cocreation_hypotheses("Groove leak on Line 2", qe_gemba_clue="Chatter mark on land")
    assert 2 <= len(cocreate["hypotheses"]) <= 3

    # Native Matplotlib Fishbone PNG fallback (< 800 KiB, _v01_<sha8>.png)
    fb_res = mermaid_8d.render_fishbone_with_local_fallback(
        "Seal Groove Leak",
        {"Machine": [{"cause": "Tool wear > 0.12 mm", "status": "CONFIRMED_BY_TEST"}], "Measurement": [{"cause": "Camera threshold", "status": "VERIFIED"}]},
        output_png_path=tmp_path / "fishbone.png",
        case_id="CAUSAL-01",
    )
    fb_png = Path(fb_res["fallback_png"]["png_path"])
    assert fb_png.is_file()
    assert fb_png.stat().st_size <= 800 * 1024

    # 3-Step Context Gate + Multimodal Subagent Sanitizer
    gate = case_kb_manager.build_context_understanding_gate(
        master,
        applicable_specs_summary="Surface Ra <= 0.8 um",
        open_questions=["Warehouse stock count?"],
    )
    assert "Understood" in gate["three_line_mirror_markdown"]
    assert gate["blocks_urgent_d3"] is False

    req = case_kb_manager.prepare_spec_research_request(
        request_id="SPEC-001",
        objective="Check groove finish specification",
        product_component="Hydraulic Housing",
        document_scope="Surface finish & sealing groove tolerances",
        questions=["What is max Ra_um?"],
        user_context="Photo data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA attached",
        extra_payload={"attachments": ["defect_photo.png"], "image_bytes": b"raw_bytes"},
    )
    assert req["attachments_forwarded"] is False
    assert req["share_files"] is False
    assert "data:image" not in str(req["handoff_payload"])


def test_pure_2sheet_excel_overflow_d6_proposed_lock_and_backup_rehydration(tmp_path: Path) -> None:
    master = case_kb_manager.create_empty_case("EXP-150", "Pure 2-Sheet & Rehydration Verification")
    case_kb_manager.register_action_item(
        master, discipline="D5", description="Install laser Poka-Yoke interlock", status="PROPOSED"
    )
    case_kb_manager.register_action_item(
        master, discipline="D6", description="Validated 300 pcs c=0 run on Line 2", status="VERIFIED"
    )
    proj = case_kb_manager.project_d6_implemented_actions(master)
    assert len(proj["eligible_d6_actions"]) == 1
    assert len(proj["blocked_proposed_actions"]) == 1

    # D6 PROPOSED lock in both audit_8d_report and export_8d_suite
    rep_with_proposed = {
        "case_id": "EXP-150",
        "part_number": "PN-500",
        "report_date": "2026-12-15",
        "safety_assessed": True,
        "d1_champion": "Lead Quality Engineer",
        "d1_team": ["Lead Quality Engineer", "Process Engineering Lead"],
        "d2_problem": "Groove scratch",
        "d2_msa_verified": True,
        "d2_kt_is_is_not": True,
        "d3_containment": "100% sorted",
        "d3_balance_closed": True,
        "d3_clean_point": "CP-01",
        "d3_clean_point_marking": "Green dot on flange",
        "d4_rco": "Carbide insert chipping",
        "d4_rco_systemic": "Tool-life counter absent",
        "d4_rce": "EOL camera threshold wide",
        "d4_escape_cp_reference": "CP-OP90",
        "d4_switch_on_off_verified": True,
        "d4_reverse_logic_passed": True,
        "d5_pca_occurrence": "Auto tool-life PLC lock",
        "d5_pca_escape": "Recalibrated vision threshold + Red-Rabbit",
        "d5_red_rabbit_defined": True,
        "d6_stats_verified": True,
        "d6_cut_in_id": "LOT-88",
        "d6_red_rabbit_verified": True,
        "d6_actions": [{"description": "Unimplemented idea", "status": "PROPOSED"}],
        "d7_pfmea_ap_updated": True,
        "d7_fmea_revision": "PFMEA-REV-07",
        "d7_control_plan_2024_updated": True,
        "d7_read_across_done": True,
        "d8_lessons_learned": True,
        "d8_management_signoff": True,
    }
    scored = audit_8d_report.score_8d_report(rep_with_proposed)
    assert scored["overall_basic"] == "NOK"
    assert any(c.get("check") == "D6_PROPOSED_ACTION_LOCK" for c in scored["extended_checks"])

    with pytest.raises(ValueError, match="PROPOSED"):
        export_8d_suite.export_report(
            "8d_en",
            {"title": "Blocked D6", "d6_actions": [{"description": "Idea only", "status": "PROPOSED"}]},
            tmp_path / "blocked.xlsx",
            lang="en",
        )

    # Pure 2-sheet export with > 900-char field, formula-injection prefix, and automatic companion Case_Backup_Handoff.md
    long_d4_text = (
        "=Switch-on/off verification [EV-001] [CALC-001]: "
        + ("Controlled spindle load step trials across 25 fixtures confirmed repeatable groove scoring above 0.12 mm flank wear. " * 10)
    ).strip()
    assert len(long_d4_text) > 1000

    res = export_8d_suite.export_report(
        "8d_en",
        {
            "customer_ref": "CUST-901",
            "internal_ref": "EXP-150",
            "title": "Groove Scratch Investigation",
            "part_number_rev": "PN-500-B",
            "d4_verification_proof": long_d4_text,
        },
        tmp_path / "customer_8d.xlsx",
        lang="en",
        case_kb=master,
        versioned_filename=True,
    )
    xlsx_p = Path(res["output_path"])
    backup_p = Path(res["backup_handoff_path"])
    assert xlsx_p.is_file() and "_v01_" in xlsx_p.name
    assert backup_p.is_file() and "_Case_Backup_Handoff_v01_" in backup_p.name
    assert res["export_contract"]["customer_excel_pure"] is True
    assert len(res["overflow_fields"]) == 1

    wb = openpyxl.load_workbook(xlsx_p, data_only=False)
    s1_val = str(wb["8D Report"]["C31"].value)
    assert not s1_val.startswith("=")  # Formula injection neutralized
    assert len(s1_val) <= 950
    assert "EV-001" in s1_val
    wb.close()

    # 1. Lossless rehydration from Case_Backup_Handoff.md
    rehyd_md = case_kb_manager.rehydrate_case_from_backup_or_xlsx(backup_p)
    assert rehyd_md["rehydration_mode"] == "LOSSLESS_BACKUP_HANDOFF_MD"
    assert rehyd_md["case_kb"]["case_id"] == "EXP-150"

    # 2. Emergency fallback rehydration directly from pure customer .xlsx (recovering unabridged > 900-char Sheet-2 overflow!)
    rehyd_xlsx = case_kb_manager.rehydrate_case_from_backup_or_xlsx(xlsx_p)
    assert "XLSX" in rehyd_xlsx["rehydration_mode"]
    assert "Controlled spindle load step trials across 25 fixtures" in str(rehyd_xlsx["case_kb"])
    assert len(rehyd_xlsx["overflow_fields_recovered"]) >= 1

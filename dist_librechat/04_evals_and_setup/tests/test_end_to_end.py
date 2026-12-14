"""Comprehensive End-to-End Test Suite for Blame the Process (LibreChat Automotive 8D & Risk Assistant).

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import fitz
import openpyxl
import pytest
import tiktoken
from PIL import Image, ImageDraw
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[3]
DIST_ROOT = REPO_ROOT / "dist_librechat"
SCRIPTS_DIR = DIST_ROOT / "03_librechat_skills" / "scripts"
REFS_DIR = DIST_ROOT / "03_librechat_skills" / "references"
TEMPLATES_DIR = REFS_DIR / "templates"
KB_DIR = DIST_ROOT / "02_file_search_kb"
PROMPTS_DIR = DIST_ROOT / "01_prompts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_8d_report  # noqa: E402
import case_kb_manager  # noqa: E402
import escalation_evaluator  # noqa: E402
import export_8d_suite  # noqa: E402
import fmea_ap_engine  # noqa: E402
import image_prep  # noqa: E402
import mermaid_8d  # noqa: E402
import rca_validator  # noqa: E402
import risk_excel_generator_v3_1 as risk_v3  # noqa: E402
import stats_8d  # noqa: E402
import validate_skill_bundle  # noqa: E402
import vda63_scorer  # noqa: E402
import vision_evidence_ingestor as vision_ingestor  # noqa: E402


def _make_sample_png(path: Path, color: tuple[int, int, int] = (37, 55, 70)) -> Path:
    img = Image.new("RGB", (400, 260), color=(244, 246, 248))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 380, 240], outline=color, width=6)
    draw.line([20, 20, 380, 240], fill=(198, 40, 40), width=4)
    img.save(path, format="PNG")
    return path


def _make_sample_pdf(path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=420)
    page.insert_text((72, 100), "TEST DRAWING REV A - OD 24.00 +/- 0.05 mm", fontsize=14)
    doc.save(path)
    doc.close()
    return path


# ---------------------------------------------------------------------------
# 1. Governance, MIT Licensing, Prompt Budget & Subagent Cleanup
# ---------------------------------------------------------------------------


def test_governance_and_mit_licenses() -> None:
    root_lic = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    dist_lic = (DIST_ROOT / "LICENSE").read_text(encoding="utf-8")
    notices = (REPO_ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

    for text in (root_lic, dist_lic):
        assert "MIT License" in text
        assert "David Oertel" in text

    import tomllib

    assert "Quality-Engineering-Skills" in notices
    meta = tomllib.loads(pyproject)["project"]
    assert any(a.get("name") == "David Oertel" for a in meta["authors"])
    assert meta["license"]["text"] == "MIT"


def test_system_prompt_token_budget_and_subagent_contract() -> None:
    prompt_path = PROMPTS_DIR / "00_main_blame_the_process_system_prompt.md"
    raw = prompt_path.read_text(encoding="utf-8")
    assert 'author: "David Oertel"' in raw
    assert 'license: "MIT"' in raw
    assert "## Runtime & Tool Context" in raw

    below_fm = raw.split("\n---\n", 1)[1]
    xml_body = below_fm.split("\n---\n", 1)[1]
    enc = tiktoken.get_encoding("o200k_base")
    xml_tokens = len(enc.encode(xml_body))
    body_tokens = len(enc.encode(below_fm))
    assert 1900 <= xml_tokens <= 2200, f"XML body tokens {xml_tokens} outside [1900, 2200]"
    assert body_tokens <= 2200, f"Prompt body tokens {body_tokens} > 2200"

    contracts = json.loads((PROMPTS_DIR / "subagent_handoff_contracts.json").read_text(encoding="utf-8"))
    subagents = contracts["subagents"]
    assert len(subagents) == 1
    assert subagents[0]["display_name"] == "Internal Spec RAG"
    assert subagents[0]["mandatory"] is False
    assert subagents[0]["share_files"] is False

    contracts_txt = json.dumps(contracts)
    for removed in ("Web Research", "FMEA Advisor", "VDA 6.3 Audit Assistent"):
        assert removed not in contracts_txt


# ---------------------------------------------------------------------------
# 2. Knowledge Base & 10 Modular LibreChat Skills Validation
# ---------------------------------------------------------------------------


def test_kb_and_10_modular_skill_bundles() -> None:
    nav = json.loads((KB_DIR / "00_kb_navigation_index.json").read_text(encoding="utf-8"))
    assert nav["total_documents"] == 20
    assert nav["tier_counts"]["TIER_1_OPERATIVE"] == 14
    assert nav["tier_counts"]["TIER_2_FULL_STANDARD"] == 6
    md_files = [p for p in KB_DIR.rglob("*.md")]
    assert len(md_files) == 20

    core_index = json.loads(
        (DIST_ROOT / "03_librechat_skills" / "skills" / "8d-case-core" / "references" / "kb_index.json").read_text(
            encoding="utf-8"
        )
    )
    assert core_index["total_documents"] == 20

    res = validate_skill_bundle.validate_bundle(DIST_ROOT / "03_librechat_skills")
    assert res["passed"] is True, res["errors"]
    assert res["skills_checked"] == 10


# ---------------------------------------------------------------------------
# 3. Core Case Management, Hard Stops & Escalation Evaluator
# ---------------------------------------------------------------------------


def test_case_kb_manager_gates_and_qdx(tmp_path: Path) -> None:
    csv_sample = tmp_path / "lot_measurements.csv"
    csv_sample.write_text("part,force_n\n1,310.2\n2,312.4\n", encoding="utf-8")

    master = case_kb_manager.create_empty_case("CASE-100", "Seal Leakage Field")
    src = case_kb_manager.ingest_file(master, csv_sample, role="measurement_data")
    assert src["src_id"] == "SRC-001"
    assert len(src["sha256"]) == 64

    # Trigger Hard Stops
    master["d3_containment"] = {
        "suspect_qty": 100,
        "sorted_ok": 70,
        "sorted_nok": 10,
        "scrap_or_rework": 0,  # unallocated 20!
        "clean_point": "",
        "text": "Parts will be sorted next week.",
    }
    master["d4_root_cause"] = {
        "rco_technical": "Operator error during crimping step.",
        "rco_systemic": "",
        "rce_technical": "",
        "rce_systemic": "",
        "verified": False,
    }
    master["d5_corrective_actions"] = {
        "occurrence_pca": ["Operator retrained on fixture placement."],
        "escape_pca": [],
        "poka_yoke_level": "",
        "ppap_ppa_required": False,
    }
    master["d6_effectiveness"] = {"verified": False, "evidence_summary": "", "d3_exit_date": "2026-12-20"}

    audit = case_kb_manager.audit_case(master)
    assert audit["audit_passed"] is False
    gates = {h["gate"] for h in audit["hard_stops"]}
    assert {
        "D3_MASS_BALANCE",
        "D3_FUTURE_TENSE",
        "D4_NO_HUMAN_ERROR_SHORTCUT",
        "D4_ESCAPE_CHAIN_REQUIRED",
        "D5_NO_TRAINING_ONLY_PCA",
        "D6_PREMATURE_D3_EXIT",
    }.issubset(gates)
    assert audit["six_m_status"]["blindspot_alert"] is True

    m_path = tmp_path / "case_kb_master.json"
    b_path = tmp_path / "case_briefing.md"
    case_kb_manager.save_master(master, m_path, b_path)
    assert m_path.is_file()
    briefing = b_path.read_text(encoding="utf-8")
    assert "CASE-100" in briefing
    assert "D3_MASS_BALANCE" in briefing

    xml_out = tmp_path / "case_qdx.xml"
    xml_str = case_kb_manager.export_case_xml(master, xml_out)
    assert "<CaseId>CASE-100</CaseId>" in xml_str
    assert xml_out.is_file()


def test_escalation_evaluator_all_4_scenarios(tmp_path: Path) -> None:
    master = case_kb_manager.create_empty_case("CASE-ESC", "Escalation Test")

    # 1. Safety + Field / Multi-OEM -> L3_RED + mandatory Risk Assessment v3
    r_red = escalation_evaluator.evaluate_escalation(
        master,
        {
            "safety_regulatory_risk": True,
            "field_exposure": True,
            "multi_oem_impact": True,
            "clean_point": True,
            "fmea_severity": 10,
            "evidence_ids": ["EV-001"],
        },
        pass_id="PASS_D0",
    )
    assert r_red["escalation_tier"] == "L3_RED"
    assert any("automotive-risk-assessment-v3" in s for s in r_red["recommended_next_skills_and_subagents"])
    assert r_red["human_confirmation_required"] is True

    # 2. Missing critical inputs -> Precautionary Hold blocks L0_GREEN
    r_hold = escalation_evaluator.evaluate_escalation(
        master,
        {
            "safety_regulatory_risk": None,
            "field_exposure": False,
            "multi_oem_impact": None,
            "clean_point": True,
        },
        pass_id="PASS_D0",
    )
    assert r_hold["precautionary_hold"] is True
    assert r_hold["escalation_tier"] != "L0_GREEN"
    assert "safety_regulatory_risk" in r_hold["missing_critical_inputs"]

    # 3. D0 -> D3 Drift (L1_YELLOW -> L2_ORANGE on unclosed transit balance)
    r_d0 = escalation_evaluator.evaluate_escalation(
        master,
        {
            "safety_regulatory_risk": False,
            "field_exposure": False,
            "multi_oem_impact": False,
            "clean_point": False,
            "oem_warehouse_exposure": True,
            "fmea_severity": 6,
        },
        pass_id="PASS_D0",
    )
    master["current_escalation"] = r_d0
    r_d3 = escalation_evaluator.evaluate_escalation(
        master,
        {
            "safety_regulatory_risk": False,
            "field_exposure": False,
            "multi_oem_impact": False,
            "clean_point": False,
            "transit_exposure": True,
            "unallocated_qty": 120,
            "sorting_scrap_pct": 7.5,
            "fmea_severity": 6,
        },
        pass_id="PASS_D3",
    )
    assert r_d3["escalation_tier"] == "L2_ORANGE"
    assert "L2_ORANGE" in r_d3["escalation_drift"]
    m_path = tmp_path / "case.json"
    b_path = tmp_path / "briefing.md"
    escalation_evaluator.persist_escalation_and_briefing(master, r_d3, m_path, b_path)
    assert "Escalation Tier:" in b_path.read_text(encoding="utf-8")

    # 4. Contained cosmetic single-lot -> L0_GREEN
    fresh = case_kb_manager.create_empty_case("CASE-LOW", "Minor Scratch")
    r_green = escalation_evaluator.evaluate_escalation(
        fresh,
        {
            "safety_regulatory_risk": False,
            "field_exposure": False,
            "multi_oem_impact": False,
            "clean_point": True,
            "fmea_severity": 3,
        },
        pass_id="PASS_D0",
    )
    assert r_green["escalation_tier"] == "L0_GREEN"
    assert r_green["precautionary_hold"] is False


# ---------------------------------------------------------------------------
# 4. Vision Inspector, Image Prep, RCA Validator & Mermaid
# ---------------------------------------------------------------------------


def test_multimodal_vision_guardrails_and_image_prep(tmp_path: Path) -> None:
    png = _make_sample_png(tmp_path / "crack.png")
    crops = image_prep.generate_lossless_quadrant_crops(png, tmp_path / "crops")
    assert len(crops) == 4
    assert all(Path(c["path"]).is_file() for c in crops)

    pdf = _make_sample_pdf(tmp_path / "drawing.pdf")
    pdf_out = image_prep.render_pdf_page_and_crop(pdf, 0, tmp_path / "pdf_crops")
    assert Path(pdf_out["full_png"]).is_file()
    assert len(pdf_out["quadrants"]) == 4

    master = case_kb_manager.create_empty_case("CASE-VIS", "Housing Crack")
    src = vision_ingestor.register_visual_source(master, png)

    # Reject speculative language inside VISUAL_OBSERVATION
    with pytest.raises(ValueError):
        vision_ingestor.add_vision_evidence(
            master,
            src_id=src["src_id"],
            modality="DAMAGE_PHOTO",
            evidence_kind="VISUAL_OBSERVATION",
            summary="Crack at weld seam probably caused by operator error.",
        )

    # Valid observation with unreadable callout
    ev_obs = vision_ingestor.add_vision_evidence(
        master,
        src_id=src["src_id"],
        modality="DAMAGE_PHOTO",
        evidence_kind="VISUAL_OBSERVATION",
        summary="Linear crack 3.2 mm along housing crimp radius.",
        scale_present=True,
        unreadable_items=["Serial stamp digit 5"],
    )
    assert ev_obs["verification_status"] == "VERIFIED"
    assert vision_ingestor.UNREADABLE_MARKER in ev_obs["unreadable_items"][0]

    # Reject DERIVED_HYPOTHESIS marked VERIFIED
    with pytest.raises(ValueError):
        vision_ingestor.add_vision_evidence(
            master,
            src_id=src["src_id"],
            modality="DAMAGE_PHOTO",
            evidence_kind="DERIVED_HYPOTHESIS",
            verification_status="VERIFIED",
            summary="Excessive press tonnage initiated tear.",
            derived_from_ev_ids=[ev_obs["ev_id"]],
            verification_required="Measure press force curve on good vs. NOK lots.",
        )

    graph = {
        "nodes": [{"id": "N1", "label": "Stamping"}, {"id": "N2", "label": "Vision Check"}],
        "edges": [{"from": "N1", "to": "N2", "label": "Batch A"}],
        "escape_points": ["N2"],
    }
    ev_hyp = vision_ingestor.add_vision_evidence(
        master,
        src_id=src["src_id"],
        modality="SCHEMATIC_PROCESS_FLOW",
        evidence_kind="DERIVED_HYPOTHESIS",
        summary="Micro-burr passed station N2 due to lighting threshold drift.",
        derived_from_ev_ids=[ev_obs["ev_id"]],
        verification_required="Challenge N2 with calibrated Red-Rabbit parts.",
        diagram_graph=graph,
    )
    assert ev_hyp["verification_status"] == "HYPOTHESIS"
    mmd = vision_ingestor.render_diagram_graph_mermaid(graph)
    assert "Escape Point: Vision Check" in mmd

    vision_ingestor.persist_case_and_briefing(
        master, tmp_path / "vis.json", tmp_path / "vis_briefing.md"
    )
    assert "Visual Evidence Summary" in (tmp_path / "vis_briefing.md").read_text(encoding="utf-8")


def test_rca_validator_and_mermaid_slate() -> None:
    ishikawa = {
        "Man": [{"cause": "Ergonomic reach offset", "evidence_coverage": "HIGH"}],
        "Machine": [{"cause": "Servo press drift", "evidence_coverage": "HIGH"}],
        "Method": [{"cause": "Missing torque window check", "evidence_coverage": "MEDIUM"}],
        "Material": [{"cause": "Hardness scatter", "evidence_coverage": "HIGH"}],
        "Measurement": [],
        "Milieu": [{"cause": "Shop ambient dust", "evidence_coverage": "LOW"}],
    }
    kt = [
        {"dimension": "What", "is_text": "Cracked flange", "is_not_text": "Intact bore", "distinction": "Wall thickness", "change": "Die swap"},
        {"dimension": "Where", "is_text": "Line 2", "is_not_text": "Line 1", "distinction": "Fixture type", "change": "Shift B maintenance"},
        {"dimension": "When", "is_text": "After Nov 10", "is_not_text": "Prior lots", "distinction": "Coil lot B4", "change": "New steel coil"},
        {"dimension": "Extent", "is_text": "2.4% of lot", "is_not_text": "0% Line 1", "distinction": "Local", "change": "Coil change"},
    ]
    rco = ["Crimped seam splits", "Die clearance exceeds 0.18 mm", "Shim calibration interval omitted in PM schedule"]
    rce = ["Split seam shipped", "Vision threshold set at 0.5 mm", "No Red-Rabbit challenge test specified in Control Plan"]

    pkg = rca_validator.validate_rca_package(ishikawa, rco, rce, kt)
    assert pkg["passed"] is True
    assert pkg["six_m_governance"]["gap_alert"] is True
    assert pkg["rco_reverse_test"]["reverse_statements"][0].startswith("Because ")

    ish_mmd = mermaid_8d.render_ishikawa_5why_hybrid("CASE-100", ishikawa, rco, rce)
    assert "flowchart RL" in ish_mmd
    assert "#253746" in ish_mmd
    assert "RCO_W1" in ish_mmd and "RCE_W1" in ish_mmd

    fta = mermaid_8d.render_fta("Seal Burst", [{"gate": "AND", "label": "High Pressure + Thin Wall", "events": ["Valve Stuck", "Wall < 0.8mm"]}])
    assert "flowchart TD" in fta


# ---------------------------------------------------------------------------
# 5. Statistics, FMEA AP, 8D Auditor & VDA 6.3 Scorer
# ---------------------------------------------------------------------------


def test_stats_8d_reference_values() -> None:
    # c=0 Binomial exact reference values
    binomial_vals = [stats_8d.c0_sample_size_binomial(p, 0.95) for p in (0.05, 0.02, 0.01, 0.005)]
    assert binomial_vals == [59, 149, 299, 598]

    # c=0 Hypergeometric finite lot verification
    lot_n = 500
    hyp_n = stats_8d.c0_sample_size_hypergeometric(lot_n, 0.05, 0.95)
    assert stats.hypergeom.pmf(0, lot_n, 25, hyp_n) <= 0.05
    assert stats.hypergeom.pmf(0, lot_n, 25, hyp_n - 1) > 0.05

    pareto = stats_8d.pareto_analysis({"Burr": 50, "Crack": 30, "Scratch": 10, "Dent": 10})
    assert pareto["items"][0]["category"] == "Burr"

    msa1 = stats_8d.msa_type1_cg_cgk([10.001, 9.999, 10.000, 10.002, 9.998], reference_value=10.0, tolerance=0.2)
    assert msa1["capable"] is True

    grr = stats_8d.msa_vda5_gage_rr(tolerance=1.0, ev=0.01, av=0.005, pv=0.1)
    assert grr["verdict"] == "CAPABLE"

    kappa = stats_8d.cohens_kappa(["OK", "OK", "NOK", "OK", "NOK", "NOK"], ["OK", "OK", "NOK", "OK", "NOK", "NOK"])
    assert kappa["kappa"] == 1.0

    spc = stats_8d.spc_capability([10.0, 10.01, 9.99, 10.02, 9.98, 10.0], lsl=9.8, usl=10.2)
    assert spc["cpk"] >= 1.33 and spc["is_normal"] is True

    comp = stats_8d.two_group_comparison([10.0, 10.1, 10.05, 10.02], [11.2, 11.4, 11.3, 11.25])
    assert comp["significant_shift_alpha_0_05"] is True

    fisher = stats_8d.fisher_exact_2x2([[0, 30], [12, 18]])
    assert fisher["significant_alpha_0_05"] is True

    fdr = stats_8d.benjamini_hochberg_fdr([0.001, 0.02, 0.40])
    assert fdr["rejected_count"] == 2


def test_fmea_ap_audit_8d_and_vda63() -> None:
    ap = fmea_ap_engine.calculate_action_priority(9, 4, 5)
    assert ap["action_priority"] == "H"
    assert ap["legacy_rpn_prohibited"] is True

    cp = fmea_ap_engine.check_control_plan_2024_readiness(
        {
            "poka_yoke_verification": "Optical sensor interlock",
            "red_rabbit_frequency": "Every shift start",
            "reaction_plan": "Stop press, quarantine from last good check",
            "safe_launch_plan": "First 3 lots 100% sorted",
        }
    )
    assert cp["ready"] is True

    ppa = fmea_ap_engine.check_vda2_ppa_triggers(["tooling_or_cavity_change"])
    assert ppa["ppa_ppap_notification_required"] is True
    assert ppa["approval_status"] == "PENDING_HUMAN_REVIEW"

    # VDA 8D auditor: 1 NOK -> Overall Basic = NOK
    bad_8d = {
        "case_id": "SUP-8D-01",
        "part_number": "P-100",
        "report_date": "2026-12-10",
        "safety_assessed": True,
        "d1_champion": "M. Smith",
        "d1_team": ["M. Smith", "A. Lee"],
        "d2_problem": "Leak at crimp",
        "d2_msa_verified": True,
        "d2_kt_is_is_not": True,
        "d3_containment": "100% sorted and quarantined.",
        "d3_balance_closed": True,
        "d3_clean_point": "CP-20261210",
        "d4_rco": "Operator error on crimping press",  # triggers SQE-10 NOK!
        "d4_rce": "No automatic sensor check",
        "d5_pca_occurrence": "Adjusted press stop mechanically",
        "d5_pca_escape": "Added vision interlock",
        "d5_red_rabbit_defined": True,
        "d6_stats_verified": True,
        "d6_cut_in_id": "LOT-99",
        "d6_red_rabbit_verified": True,
        "d7_pfmea_ap_updated": True,
        "d7_control_plan_2024_updated": True,
        "d8_lessons_learned": True,
        "d8_management_signoff": True,
    }
    score = audit_8d_report.score_8d_report(bad_8d)
    assert score["overall_basic"] == "NOK"
    assert any(t["id"] == "SQE-10" for t in score["fired_sqe_triggers"])
    assert "NOK" in score["supplier_rejection_draft"]

    # VDA 6.3 (*) downgrade tests
    res_b = vda63_scorer.score_vda63_audit(
        [
            {"id": "6.1.1", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "6.3.1", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "6.4.1", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "6.4.2", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "6.5.1", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "7.4", "element": "P7", "score": 4, "is_asterisk": True},
            {"id": "7.5", "element": "P7", "score": 10, "is_asterisk": False},
        ]
    )
    assert res_b["final_grade"] == "B" or res_b["final_grade"] == "C"
    assert res_b["downgraded"] is True

    res_c = vda63_scorer.score_vda63_audit(
        [
            {"id": "6.1.1", "element": "P6", "score": 10, "is_asterisk": False},
            {"id": "7.4", "element": "P7", "score": 0, "is_asterisk": True},
        ]
    )
    assert res_c["final_grade"] == "C"

    counter = vda63_scorer.generate_frame_lock_counter_argument(
        "CASE-100", "Die clearance drift", "Raw coil thickness scatter"
    )
    assert 150 <= len(counter.split()) <= 250


# ---------------------------------------------------------------------------
# 6. All 5 VDA/AIAG Excel Templates & 4-Module Risk Assessment v3.1
# ---------------------------------------------------------------------------


def test_all_5_templates_clean_and_excel_suite_exports(tmp_path: Path) -> None:
    for tpl in sorted(TEMPLATES_DIR.glob("*.xlsx")):
        chk = risk_v3.verify_xlsx(tpl)
        assert chk["status"] == "PACKAGE_CHECK_PASSED", f"{tpl.name}: {chk}"

    # Strict English-only export enforcement
    with pytest.raises(ValueError):
        export_8d_suite.export_report("8d_en", {}, tmp_path / "fail.xlsx", lang="de")

    # Refuse overwrite of template source
    with pytest.raises(ValueError):
        export_8d_suite.export_report(
            "8d_en",
            {"internal_ref": "X"},
            TEMPLATES_DIR / "VDA_AIAG_8D_Report_Template_EN.xlsx",
            lang="en",
        )

    chart_png = _make_sample_png(tmp_path / "pareto_plot.png")
    out_8d = tmp_path / "exported_8d.xlsx"
    res_8d = export_8d_suite.export_report(
        "8d_en",
        {
            "customer_ref": "OEM-88412",
            "internal_ref": "INT-2026-042",
            "title": "Crimped Sleeve Leakage on Housing",
            "part_number_rev": "PN-7700-REV-C",
            "complaint_date": "2026-12-10",
            "status_date": "2026-12-14",
            "complaint_type": "0-km",
            "safety_relevant": "N",
            "d4_verification_proof": "Switch-on/off force curves confirm separation.",
        },
        out_8d,
        lang="en",
        attachments=[
            {
                "attachment_id": "A1",
                "discipline": "D4",
                "description": "Fracture Pareto & Force Curve",
                "source_ref": "EV-001 / SRC-001",
                "sha256": "abc123def456",
                "image_path": chart_png,
                "sheet1_field": "d4_verification_proof",
            }
        ],
    )
    assert res_8d["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"
    wb = openpyxl.load_workbook(out_8d, data_only=False)
    ws1 = wb["8D Report"]
    ws2 = wb["Attachments"]
    assert len(ws1._images) == 0  # ZERO image overlays on Sheet 1
    assert len(ws2._images) == 1  # Embedded proportionally on Sheet 2
    assert "[see Attachment A1: Fracture Pareto & Force Curve]" in str(ws1["C31"].value)
    assert "#NAME?" not in str(ws2["C4"].value)
    wb.close()

    # 5-Why export roundtrip
    out_5w = tmp_path / "exported_5w.xlsx"
    res_5w = export_8d_suite.export_report(
        "5w_en",
        {
            "case_id": "INT-2026-042",
            "analysis_date": "2026-12-14",
            "problem_statement": "Seam gap > 0.15 mm",
            "lead_engineer": "Quality Engineering Lead",
            "occ_why1": "Insufficient crimp stroke",
            "occ_why2": "Stop shim worn 0.25 mm",
            "occ_why3": "PM interval missing",
            "occ_ev1": "EV-002",
            "occ_rev1": "PASS",
        },
        out_5w,
        lang="en",
    )
    assert res_5w["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"

    # Ishikawa export roundtrip
    out_ish = tmp_path / "exported_ish.xlsx"
    res_ish = export_8d_suite.export_report(
        "ishikawa_en",
        {
            "case_id": "INT-2026-042",
            "date": "2026-12-14",
            "problem_title": "Seam gap on housing",
            "ishikawa_6m": {"Machine": [{"cause": "Shim wear", "evidence_coverage": "HIGH", "verified": "Y", "ev_id": "EV-002"}]},
        },
        out_ish,
        lang="en",
    )
    assert res_ish["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"

    # Quality Alert with OK / NOK photo anchors
    ok_png = _make_sample_png(tmp_path / "ok.png", color=(46, 125, 50))
    nok_png = _make_sample_png(tmp_path / "nok.png", color=(198, 40, 40))
    out_qa = tmp_path / "exported_qa.xlsx"
    res_qa = export_8d_suite.export_report(
        "qa_en",
        {
            "alert_id": "QA-2026-09",
            "case_ref": "INT-2026-042",
            "part_number": "PN-7700-REV-C",
            "effective_date": "2026-12-11",
            "owner": "Plant Quality Lead",
            "clean_point_id": "CP-20261211-SHIFT1",
            "defect_description": "Verify continuous crimp bead closure prior to packing.",
            "immediate_containment": "100% visual gauge check on all Line 2 WIP.",
        },
        out_qa,
        lang="en",
        ok_image_path=ok_png,
        nok_image_path=nok_png,
    )
    assert res_qa["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"
    wb_qa = openpyxl.load_workbook(out_qa)
    assert len(wb_qa["Quality Alert"]._images) == 2
    wb_qa.close()


def test_risk_assessment_v3_modules_and_cli(tmp_path: Path) -> None:
    # Check Wilson 95% lower bound exact bound
    w_100 = risk_v3.wilson_lower(100, 100)
    assert 0.970 < w_100 < 0.976

    # Reject FMEA_ORDINAL_ONLY in probability module
    bad_fmea_payload = {
        "schema_version": "2.0",
        "modules": {"general_risk": True, "probability": True},
        "case": {"id": "RA-BAD", "title": "Invalid FMEA Prob", "source_ids": ["SRC-001"]},
        "sources": [{"id": "SRC-001", "kind": "file", "name": "fmea.xlsx", "locator": "row 5"}],
        "probability_chains": [{"basis": "FMEA_ORDINAL_ONLY", "nodes": [{"name": "Occurrence", "probability": 0.5}]}],
    }
    with pytest.raises(ValueError):
        risk_v3.evaluate_and_export(bad_fmea_payload, tmp_path / "bad_fmea.xlsx")

    # Reject containment overcount (accounted > N0)
    overcount_payload = {
        "schema_version": "2.0",
        "modules": {"general_risk": True, "containment": True},
        "case": {"id": "RA-OVR", "title": "Overcount", "n0": 100, "source_ids": ["SRC-001"]},
        "sources": [{"id": "SRC-001", "kind": "file", "name": "stock.csv", "locator": "plant"}],
        "population": [
            {"location": "plant", "quantity": 70},
            {"location": "warehouse", "quantity": 50},
        ],
    }
    with pytest.raises(ValueError):
        risk_v3.evaluate_and_export(overcount_payload, tmp_path / "bad_ovr.xlsx")

    # Modules 1 & 2 succeed WITHOUT quantity or n0, AND People HIGH triggers PSCR escalation
    no_qty_payload = {
        "schema_version": "2.0",
        "modules": {"general_risk": True, "probability": True, "containment": False, "detection_model": True},
        "case": {
            "id": "RA-2026-01",
            "title": "Primary Seal Integrity Assessment",
            "part_number": "PN-7700-REV-C",
            "assessment_date": "2026-12-14",
            "assessors": "Plant Quality Lead / Safety Engineer",
            "quantity": None,
            "n0": None,
            "source_ids": ["SRC-001"],
        },
        "sources": [{"id": "SRC-001", "kind": "file", "name": "lab_report.pdf", "locator": "sec 2"}],
        "risks": [
            {"dimension": "People", "probability": 3, "severity": 4, "rationale": "Potential pinch hazard if seal fails"},
            {"dimension": "Product Function", "probability": 3, "severity": 3, "rationale": "Gradual pressure loss"},
            {"dimension": "Customer Production", "probability": 2, "severity": 3, "rationale": "Line stop risk"},
            {"dimension": "Legal-Compliance", "probability": 2, "severity": 3, "rationale": "Non-homologated trim"},
        ],
        "probability_chains": [
            {
                "name": "Field Failure Chain",
                "reference_quantity": 25000,
                "nodes": [{"name": "Defect Escape Rate", "input_type": "OBSERVED_RATE", "probability": 0.002, "source_id": "SRC-001"}],
            }
        ],
        "cohorts": [
            {
                "name": "EOL Vision Station",
                "validated": True,
                "representative": True,
                "conditional_validated": True,
                "trial_n": 100,
                "trial_k": 100,
                "eta_claim": 1.0,
            }
        ],
    }
    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps(no_qty_payload, indent=2), encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "run_risk_agent.py"), "--input", str(payload_path), "--output-dir", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    out_data = json.loads(proc.stdout)
    assert out_data["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"
    assert out_data["pscr_escalation_required"] is True
    assert out_data["approval_status"] == "PENDING_HUMAN_REVIEW"
    assert out_data["release_decision"] == "NOT_PERFORMED"
    assert out_data["recall_decision"] == "NOT_PERFORMED"
    assert out_data["wilson_results"][0]["eta_used"] < 0.98

    # Re-export CLI verification
    reexport_out = tmp_path / "reexported_risk.xlsx"
    proc2 = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "run_risk_agent.py"),
            "--reexport-xlsx",
            out_data["output_path"],
            "--reexport-output",
            str(reexport_out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(proc2.stdout)["verify_xlsx"]["status"] == "PACKAGE_CHECK_PASSED"


def test_adversarial_evaluator_regressions(tmp_path: Path) -> None:
    # 1. [DATA MISSING] sentinel must block L0_GREEN and string booleans coerce cleanly
    m = case_kb_manager.create_empty_case("REG-01", "Sentinel Probe")
    r_dm = escalation_evaluator.evaluate_escalation(
        m,
        {
            "safety_regulatory_risk": "[DATA MISSING]",
            "field_exposure": "[DATA MISSING]",
            "multi_oem_impact": "[DATA MISSING]",
            "clean_point": "[DATA MISSING]",
        },
        pass_id="PASS_D0",
    )
    assert r_dm["precautionary_hold"] is True
    assert r_dm["escalation_tier"] != "L0_GREEN"
    assert len(r_dm["missing_critical_inputs"]) == 4

    r_str_bool = escalation_evaluator.evaluate_escalation(
        m,
        {
            "safety_regulatory_risk": "true",
            "field_exposure": "true",
            "multi_oem_impact": "false",
            "clean_point": "true",
        },
        pass_id="PASS_D0",
    )
    assert r_str_bool["escalation_tier"] == "L3_RED"

    # 2. D3 active future tense, suspect==0 with sorted>0, RCE/systemic human error, D5 escape retraining-only
    m["d3_containment"] = {
        "suspect_qty": 0,
        "sorted_ok": 10,
        "sorted_nok": 0,
        "scrap_or_rework": 0,
        "clean_point": "CP-1",
        "text": "We will sort the warehouse stock tomorrow.",
    }
    m["d4_root_cause"] = {
        "rco_technical": "Die wear",
        "rco_systemic": "PM skipped",
        "rce_technical": "Inspector error at EOL",
        "rce_systemic": "",
        "verified": True,
    }
    audit_m = case_kb_manager.audit_case(m)
    gates_m = {h["gate"] for h in audit_m["hard_stops"]}
    assert {"D3_MASS_BALANCE", "D3_FUTURE_TENSE", "D4_NO_HUMAN_ERROR_SHORTCUT"}.issubset(gates_m)

    rep_rce_human = {
        "case_id": "SUP-REG",
        "part_number": "P-200",
        "report_date": "2026-12-14",
        "safety_assessed": True,
        "d1_champion": "Q. Lead",
        "d1_team": ["Q. Lead", "Eng A"],
        "d2_problem": "Crack",
        "d2_msa_verified": True,
        "d2_kt_is_is_not": True,
        "d3_containment": "100% sorted",
        "d3_balance_closed": True,
        "d3_clean_point": "CP-2",
        "d4_rco": "Die wear",
        "d4_rco_systemic": "Tool PM interval missing",
        "d4_switch_on_off_verified": True,
        "d4_reverse_logic_passed": True,
        "d4_rce": "Inspector carelessness",
        "d5_pca_occurrence": "Hardened die sleeve",
        "d5_pca_escape": "Operators retrained on visual inspection",
        "d5_red_rabbit_defined": True,
        "d6_stats_verified": True,
        "d6_cut_in_id": "LOT-1",
        "d6_red_rabbit_verified": True,
        "d7_pfmea_ap_updated": True,
        "d7_control_plan_2024_updated": True,
        "d8_lessons_learned": True,
        "d8_management_signoff": True,
    }
    scored = audit_8d_report.score_8d_report(rep_rce_human)
    assert scored["overall_basic"] == "NOK"
    assert scored["columns"]["D4_N"]["basic"] == "NOK"
    assert scored["columns"]["D5_N"]["basic"] == "NOK"

    # 3. AIAG-VDA 2019 (S=9, O=6, D=1) -> M
    assert fmea_ap_engine.calculate_action_priority(9, 6, 1)["action_priority"] == "M"

    # 4. Vision guardrails: reject "caused by", non-VERIFIED status, and sanitize Mermaid
    png = _make_sample_png(tmp_path / "reg.png")
    src = vision_ingestor.register_visual_source(m, png)
    with pytest.raises(ValueError):
        vision_ingestor.add_vision_evidence(
            m,
            src_id=src["src_id"],
            modality="DAMAGE_PHOTO",
            evidence_kind="VISUAL_OBSERVATION",
            summary="Crack caused by worn punch tool.",
        )
    with pytest.raises(ValueError):
        vision_ingestor.add_vision_evidence(
            m,
            src_id=src["src_id"],
            modality="DAMAGE_PHOTO",
            evidence_kind="VISUAL_OBSERVATION",
            verification_status="PROVISIONAL",
            summary="Linear crack 2.1 mm.",
        )
    mmd_sanitized = vision_ingestor.render_diagram_graph_mermaid(
        {
            "nodes": [{"id": "N1", "label": "Check <Sensor>\nVery Long Label Exceeding Limit 44 Chars"}],
            "edges": [{"from": "N1", "to": "N1", "label": "Flow >10%"}],
            "escape_points": ["N1"],
        }
    )
    assert "<Sensor>" not in mmd_sanitized
    assert "\nVery Long" not in mmd_sanitized

    # 5. Quality Alert cleared B11/F11 placeholders & per-skill template registry filtering
    ok_png = _make_sample_png(tmp_path / "qa_ok.png", color=(46, 125, 50))
    nok_png = _make_sample_png(tmp_path / "qa_nok.png", color=(198, 40, 40))
    out_qa = tmp_path / "reg_qa.xlsx"
    export_8d_suite.export_report(
        "qa_en",
        {"alert_id": "QA-REG", "defect_description": "Verify edge"},
        out_qa,
        lang="en",
        ok_image_path=ok_png,
        nok_image_path=nok_png,
    )
    wb_qa = openpyxl.load_workbook(out_qa)
    assert (wb_qa["Quality Alert"]["B11"].value or "") == ""
    assert (wb_qa["Quality Alert"]["F11"].value or "") == ""
    wb_qa.close()

    suite_reg = json.loads(
        (DIST_ROOT / "03_librechat_skills" / "skills" / "8d-vda-aiag-excel-suite" / "references" / "template_registry.json").read_text(encoding="utf-8")
    )
    assert "risk_assessment" not in suite_reg["templates"]
    assert set(suite_reg["templates"]) == {"8d_en", "5w_en", "ishikawa_en", "qa_en"}

    # 6. Multi-cohort Wilson cascade & invalid Module 3 location rejection
    multi_payload = {
        "schema_version": "2.0",
        "modules": {"general_risk": True, "containment": True, "detection_model": True},
        "case": {"id": "RA-REG", "title": "Multi-Cohort Check", "n0": 100, "source_ids": ["SRC-001"]},
        "sources": [{"id": "SRC-001", "kind": "file", "name": "log.csv", "locator": "line 1"}],
        "population": [{"location": "consignment", "quantity": 60}],
        "cohorts": [
            {"name": "Station A", "validated": True, "representative": True, "conditional_validated": True, "trial_n": 100, "trial_k": 90, "eta_claim": 0.90},
            {"name": "Station B", "validated": True, "representative": True, "conditional_validated": True, "trial_n": 100, "trial_k": 90, "eta_claim": 0.90},
        ],
    }
    res_multi = risk_v3.evaluate_and_export(multi_payload, tmp_path / "multi_risk.xlsx")
    assert len(res_multi["wilson_results"]) == 2
    assert res_multi["combined_eta_used"] > res_multi["wilson_results"][0]["eta_used"]

    bad_loc = dict(multi_payload)
    bad_loc["population"] = [{"location": "unknown_yard", "quantity": 10}]
    with pytest.raises(ValueError):
        risk_v3.evaluate_and_export(bad_loc, tmp_path / "bad_loc.xlsx")


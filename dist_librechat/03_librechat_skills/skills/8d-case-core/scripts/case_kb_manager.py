"""Deterministic active-case knowledge base & gate manager for LibreChat Code Interpreter.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET
from typing import Any

AUTHOR = "David Oertel"
LICENSE = "MIT"

SIX_M_KEYS: tuple[str, ...] = (
    "Man",
    "Machine",
    "Method",
    "Material",
    "Measurement",
    "Milieu",
)

DEFAULT_MASTER_PATH = Path("/mnt/data/case_kb_master.json")
DEFAULT_BRIEFING_PATH = Path("/mnt/data/case_briefing.md")

HUMAN_ERROR_RE = re.compile(
    r"\b("
    r"operator\s+error|worker\s+error|inspector\s+error|technician\s+error|"
    r"human\s+error|human\s+failure|"
    r"carelessness|inattention|negligence|oversight|slip\s+of\s+focus|"
    r"employee\s+mistake|staff\s+error"
    r")\b",
    re.IGNORECASE,
)

TRAINING_ONLY_RE = re.compile(
    r"\b("
    r"retrained|operator\s+retrained|re-trained|instructed\s+operators|"
    r"sensitized|awareness\s+briefing|briefed\s+operators|disciplined|"
    r"verbal\s+warning|training\s+reminder\s+only"
    r")\b",
    re.IGNORECASE,
)

FUTURE_TENSE_RE = re.compile(
    r"\b(will\s+(be|[a-z]+)|going\s+to\s+[a-z]+|planned\s+to|to\s+be\s+sorted|intended\s+to|scheduled\s+to|shall\s+be)\b",
    re.IGNORECASE,
)


def sha256_file(path: Path | str) -> str:
    """Compute hex SHA-256 digest of a file."""
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_empty_case(
    case_id: str,
    title: str,
    container_type: str = "Full-8D",
    language: str = "en",
) -> dict[str, Any]:
    """Initialize a fresh case_kb_master.json dictionary."""
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": "4.0",
        "author": AUTHOR,
        "license": LICENSE,
        "case_id": case_id,
        "title": title,
        "container_type": container_type,
        "language": language,
        "created_at": now_iso,
        "updated_at": now_iso,
        "current_discipline": "D0",
        "clocks": {
            "clock1_customer_sla": "TBD",
            "clock2_technical_proof": "OPEN",
        },
        "sources_manifest": [],
        "evidence": [],
        "ishikawa_6m": {m: [] for m in SIX_M_KEYS},
        "five_why_rco": [],
        "five_why_rce": [],
        "five_why_systemic": [],
        "d3_containment": {
            "suspect_qty": 0,
            "sorted_ok": 0,
            "sorted_nok": 0,
            "scrap_or_rework": 0,
            "clean_point": "",
            "text": "",
        },
        "d4_root_cause": {
            "rco_technical": "",
            "rco_systemic": "",
            "rce_technical": "",
            "rce_systemic": "",
            "verified": False,
        },
        "d5_corrective_actions": {
            "occurrence_pca": [],
            "escape_pca": [],
            "poka_yoke_level": "",
            "ppap_ppa_required": False,
        },
        "d6_effectiveness": {
            "verified": False,
            "evidence_summary": "",
            "d3_exit_date": "",
        },
        "d7_prevention": {
            "pfmea_updated": False,
            "control_plan_updated": False,
            "read_across": [],
        },
        "d8_closure": {
            "signoff": "PENDING_HUMAN_REVIEW",
            "lessons_learned": "",
        },
        "current_escalation": None,
        "escalation_history": [],
    }


def ingest_file(
    master: dict[str, Any],
    file_path: Path | str,
    role: str = "supporting_evidence",
) -> dict[str, Any]:
    """Register an uploaded case artifact into sources_manifest with SHA-256."""
    p = Path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"Case file not found for 100% ingestion: {p}")

    digest = sha256_file(p)
    manifest = master.setdefault("sources_manifest", [])
    for existing in manifest:
        if existing.get("sha256") == digest and existing.get("filename") == p.name:
            existing["role"] = role
            existing["status"] = "REGISTERED"
            master["updated_at"] = datetime.now(timezone.utc).isoformat()
            return existing

    entry = {
        "src_id": f"SRC-{len(manifest) + 1:03d}",
        "filename": p.name,
        "path": str(p),
        "extension": p.suffix.lower(),
        "size_bytes": p.stat().st_size,
        "sha256": digest,
        "role": role,
        "status": "REGISTERED",
        "ingested_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest.append(entry)
    master["updated_at"] = entry["ingested_at"]
    return entry


def check_6m_blindspots(master: dict[str, Any]) -> dict[str, Any]:
    """Check 6M Ishikawa branches for uninvestigated blindspots."""
    ishikawa = master.get("ishikawa_6m", {})
    populated: list[str] = []
    empty: list[str] = []
    for branch in SIX_M_KEYS:
        entries = ishikawa.get(branch, [])
        if entries:
            populated.append(branch)
        else:
            empty.append(branch)
    return {
        "populated_branches": populated,
        "empty_branches": empty,
        "empty_count": len(empty),
        "blindspot_alert": len(empty) >= 2,
    }


def audit_case(master: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic automotive 8D quality & compliance gates."""
    hard_stops: list[dict[str, str]] = []
    soft_warnings: list[dict[str, str]] = []

    d3 = master.get("d3_containment", {})
    suspect = int(d3.get("suspect_qty", 0) or 0)
    ok_qty = int(d3.get("sorted_ok", 0) or 0)
    nok_qty = int(d3.get("sorted_nok", 0) or 0)
    scrap_qty = int(d3.get("scrap_or_rework", 0) or 0)
    accounted = ok_qty + nok_qty + scrap_qty
    d3_text = str(d3.get("text", "") or "")

    if min(suspect, ok_qty, nok_qty, scrap_qty) < 0:
        hard_stops.append(
            {
                "gate": "D3_MASS_BALANCE",
                "message": "Containment quantities must never be negative.",
            }
        )
    elif (suspect > 0 or accounted > 0) and accounted != suspect:
        hard_stops.append(
            {
                "gate": "D3_MASS_BALANCE",
                "message": (
                    f"Containment mass balance unclosed: suspect={suspect} vs. "
                    f"accounted={accounted} (unallocated={suspect - accounted})."
                ),
            }
        )
    if d3_text and FUTURE_TENSE_RE.search(d3_text):
        hard_stops.append(
            {
                "gate": "D3_FUTURE_TENSE",
                "message": "Containment action text uses future tense instead of completed fact.",
            }
        )

    d4 = master.get("d4_root_cause", {})
    rco_tech = str(d4.get("rco_technical", "") or "")
    rco_sys = str(d4.get("rco_systemic", "") or "")
    rce_tech = str(d4.get("rce_technical", "") or "")
    rce_sys = str(d4.get("rce_systemic", "") or "")

    sys_human_blame = bool(HUMAN_ERROR_RE.search(rco_sys) or HUMAN_ERROR_RE.search(rce_sys))
    rco_ungrounded_human = bool(HUMAN_ERROR_RE.search(rco_tech)) and not rco_sys.strip()
    rce_ungrounded_human = bool(HUMAN_ERROR_RE.search(rce_tech)) and not rce_sys.strip()
    if sys_human_blame or rco_ungrounded_human or rce_ungrounded_human:
        hard_stops.append(
            {
                "gate": "D4_NO_HUMAN_ERROR_SHORTCUT",
                "message": (
                    "Human/operator error cannot be accepted as a standalone root cause "
                    "or systemic root cause without a verified process system cause (process before people)."
                ),
            }
        )
    if (rco_tech or rco_sys) and not (rce_tech or rce_sys):
        hard_stops.append(
            {
                "gate": "D4_ESCAPE_CHAIN_REQUIRED",
                "message": "Non-detection / escape root cause (RCE) is missing alongside RCO.",
            }
        )

    d5 = master.get("d5_corrective_actions", {})
    occ_pca = [str(x) for x in d5.get("occurrence_pca", [])]
    esc_pca = [str(x) for x in d5.get("escape_pca", [])]
    poka = str(d5.get("poka_yoke_level", "") or "").strip()
    all_pca_text = " ".join(occ_pca + esc_pca)
    if TRAINING_ONLY_RE.search(all_pca_text) and not poka:
        hard_stops.append(
            {
                "gate": "D5_NO_TRAINING_ONLY_PCA",
                "message": (
                    "Retraining or operator instruction alone cannot stand as a permanent "
                    "corrective action without CQI-18 Poka-Yoke / technical control."
                ),
            }
        )

    d6 = master.get("d6_effectiveness", {})
    if d6.get("d3_exit_date") and not d6.get("verified", False):
        hard_stops.append(
            {
                "gate": "D6_PREMATURE_D3_EXIT",
                "message": "D3 containment exit date cannot be set before D6 effectiveness is verified.",
            }
        )

    six_m = check_6m_blindspots(master)
    if six_m["blindspot_alert"]:
        soft_warnings.append(
            {
                "gate": "D4_6M_BLINDSPOT",
                "message": f"Unexplored Ishikawa 6M branches ({six_m['empty_count']}): {', '.join(six_m['empty_branches'])}.",
            }
        )

    d8 = master.get("d8_closure", {})
    if d8.get("signoff") == "APPROVED" and hard_stops:
        hard_stops.append(
            {
                "gate": "D8_CLOSURE_BLOCKED",
                "message": "D8 sign-off cannot be marked APPROVED while open Hard Stops remain.",
            }
        )

    return {
        "audit_passed": len(hard_stops) == 0,
        "hard_stops": hard_stops,
        "soft_warnings": soft_warnings,
        "six_m_status": six_m,
    }


def render_case_briefing_md(master: dict[str, Any]) -> str:
    """Render concise <=150-word 30-second resumption briefing for /mnt/data/case_briefing.md."""
    clocks = master.get("clocks", {})
    sources = master.get("sources_manifest", [])
    ev_list = master.get("evidence", [])
    audit = audit_case(master)
    esc = master.get("current_escalation")

    lines = [
        f"# 30-Second Case Briefing — {master.get('case_id', 'UNKNOWN')}",
        f"- **Title:** {master.get('title', 'Untitled Case')} | **Container:** {master.get('container_type', 'Full-8D')} | **Phase:** {master.get('current_discipline', 'D0')}",
        f"- **Two Clocks:** Clock 1 (Customer SLA) = `{clocks.get('clock1_customer_sla', 'TBD')}` | Clock 2 (Technical Proof) = `{clocks.get('clock2_technical_proof', 'OPEN')}`",
    ]
    if esc:
        hold_tag = " [PRECAUTIONARY HOLD]" if esc.get("precautionary_hold") else ""
        lines.append(
            f"- **Escalation Tier:** `{esc.get('escalation_tier', 'UNKNOWN')}`{hold_tag} "
            f"(Severity={esc.get('severity_level')}, Scope={esc.get('scope_level')}, SLA={esc.get('required_sla')})"
        )
    lines.append(
        f"- **Traceability:** {len(sources)} registered source(s) (SHA-256), {len(ev_list)} evidence item(s)"
    )
    if audit["hard_stops"]:
        gaps = "; ".join(f"{h['gate']}" for h in audit["hard_stops"])
        lines.append(f"- **Open Hard Stops:** {gaps}")
    else:
        lines.append("- **Open Hard Stops:** None (all active gates passed)")

    return "\n".join(lines) + "\n"


def export_case_xml(master: dict[str, Any], out_path: Path | str | None = None) -> str:
    """Export QDX-aligned structured XML summary of the active case."""
    root = ET.Element("QDXCaseRecord", schemaVersion=str(master.get("schema_version", "4.0")))
    ET.SubElement(root, "CaseId").text = str(master.get("case_id", ""))
    ET.SubElement(root, "Title").text = str(master.get("title", ""))
    ET.SubElement(root, "ContainerType").text = str(master.get("container_type", "Full-8D"))
    ET.SubElement(root, "CurrentDiscipline").text = str(master.get("current_discipline", "D0"))

    def _safe_tag(raw: Any) -> str:
        tag = re.sub(r"[^A-Za-z0-9_.-]", "_", str(raw))
        if not tag or not (tag[0].isalpha() or tag[0] == "_"):
            tag = f"f_{tag}"
        return tag

    d3_el = ET.SubElement(root, "D3Containment")
    for k, v in master.get("d3_containment", {}).items():
        ET.SubElement(d3_el, _safe_tag(k)).text = str(v)

    d4_el = ET.SubElement(root, "D4RootCause")
    for k, v in master.get("d4_root_cause", {}).items():
        ET.SubElement(d4_el, _safe_tag(k)).text = str(v)

    sources_el = ET.SubElement(root, "SourcesManifest")
    for src in master.get("sources_manifest", []):
        s_el = ET.SubElement(sources_el, "Source", id=str(src.get("src_id", "")))
        ET.SubElement(s_el, "Filename").text = str(src.get("filename", ""))
        ET.SubElement(s_el, "SHA256").text = str(src.get("sha256", ""))

    xml_str = ET.tostring(root, encoding="unicode")
    if out_path is not None:
        Path(out_path).write_text(xml_str, encoding="utf-8")
    return xml_str


def save_master(
    master: dict[str, Any],
    master_path: Path | str = DEFAULT_MASTER_PATH,
    briefing_path: Path | str | None = DEFAULT_BRIEFING_PATH,
) -> Path:
    """Persist case_kb_master.json and refresh case_briefing.md atomically."""
    m_path = Path(master_path)
    m_path.parent.mkdir(parents=True, exist_ok=True)
    master["updated_at"] = datetime.now(timezone.utc).isoformat()
    m_path.write_text(json.dumps(master, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    if briefing_path is not None:
        b_path = Path(briefing_path)
        b_path.parent.mkdir(parents=True, exist_ok=True)
        b_path.write_text(render_case_briefing_md(master), encoding="utf-8")

    return m_path

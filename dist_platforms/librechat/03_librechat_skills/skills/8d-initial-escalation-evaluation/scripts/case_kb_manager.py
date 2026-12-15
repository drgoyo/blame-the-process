"""Deterministic active-case knowledge base, 100% context coverage & gate manager for LibreChat Code Interpreter.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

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
DEFAULT_INTAKE_DIR = Path("/mnt/data/intake")

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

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

USER_NUMERIC_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:[\u00b1]|(?:\+/-))?-?\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?%?(?![A-Za-z0-9_])"
)


def sha256_file(path: Path | str) -> str:
    """Compute hex SHA-256 digest of a file."""
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_numeric_tokens(text: str) -> list[str]:
    """Extract canonical numeric tokens from raw user input or text."""
    cleaned = str(text or "").replace("\x00", "")
    return [m.group(0) for m in USER_NUMERIC_TOKEN_RE.finditer(cleaned)]


def create_empty_case(
    case_id: str,
    title: str,
    container_type: str = "Full-8D",
    language: str = "en",
) -> dict[str, Any]:
    """Initialize a fresh case_kb_master.json dictionary (v1.1.0 schema)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": "4.1",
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
        "user_inputs_ledger": [],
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


def _find_source(master: dict[str, Any], src_id: str) -> dict[str, Any]:
    for entry in master.get("sources_manifest", []):
        if entry.get("src_id") == src_id:
            return entry
    raise KeyError(f"Source ID {src_id!r} not found in sources_manifest")


def sync_source_from_inventory(
    master: dict[str, Any],
    src_id: str,
    inventory_path: Path | str,
) -> dict[str, Any]:
    """Synchronize a sources_manifest entry from its <src_id>_inventory.json."""
    entry = _find_source(master, src_id)
    inv_p = Path(inventory_path)
    if not inv_p.is_file():
        raise FileNotFoundError(f"Inventory file not found: {inv_p}")
    inv = json.loads(inv_p.read_text(encoding="utf-8"))

    entry["inventory_path"] = str(inv_p.resolve())
    entry["clean_md_path"] = inv.get("clean_md_path")
    entry["nav_sidecar_path"] = inv.get("nav_sidecar_path")
    entry["file_type"] = inv.get("file_type", entry.get("extension", "").lstrip("."))
    entry["total_physical_units"] = int(inv.get("total_physical_units", 0))
    entry["required_unit_ids"] = list(inv.get("required_unit_ids", []))
    entry["consumed_unit_ids"] = list(inv.get("consumed_unit_ids", []))
    entry["scan_coverage"] = float(inv.get("scan_coverage", 0.0))
    entry["ghost_pages"] = list(inv.get("ghost_pages", []))
    entry["ghost_pages_acknowledged"] = list(inv.get("ghost_pages_acknowledged", []))
    entry["ocr_required_pages"] = list(inv.get("ocr_required_pages", []))
    entry["ocr_resolved_pages"] = list(inv.get("ocr_resolved_pages", []))
    entry["pending_vision"] = bool(inv.get("pending_vision", False))
    entry["vision_resolved_ev_ids"] = list(inv.get("vision_resolved_ev_ids", []))
    if entry.get("status") != "PROCESSED_100PCT":
        entry["status"] = str(inv.get("status", entry.get("status", "REGISTERED")))

    master["updated_at"] = datetime.now(timezone.utc).isoformat()
    return entry


def ingest_file(
    master: dict[str, Any],
    file_path: Path | str,
    role: str = "supporting_evidence",
    *,
    intake_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Register an uploaded case artifact into sources_manifest with SHA-256 (and optional auto-intake)."""
    p = Path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"Case file not found for 100% ingestion: {p}")

    digest = sha256_file(p)
    manifest = master.setdefault("sources_manifest", [])
    entry: dict[str, Any] | None = None
    for existing in manifest:
        if existing.get("sha256") == digest and existing.get("filename") == p.name:
            existing["role"] = role
            if existing.get("status") != "PROCESSED_100PCT":
                existing["status"] = "REGISTERED"
            master["updated_at"] = datetime.now(timezone.utc).isoformat()
            entry = existing
            break

    if entry is None:
        now_iso = datetime.now(timezone.utc).isoformat()
        entry = {
            "src_id": f"SRC-{len(manifest) + 1:03d}",
            "filename": p.name,
            "path": str(p),
            "extension": p.suffix.lower(),
            "size_bytes": p.stat().st_size,
            "sha256": digest,
            "role": role,
            "status": "REGISTERED",
            "scan_coverage": 0.0,
            "required_unit_ids": [],
            "consumed_unit_ids": [],
            "ghost_pages": [],
            "ghost_pages_acknowledged": [],
            "ocr_required_pages": [],
            "ocr_resolved_pages": [],
            "pending_vision": p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"},
            "vision_resolved_ev_ids": [],
            "inventory_path": None,
            "clean_md_path": None,
            "ingested_at": now_iso,
        }
        manifest.append(entry)
        master["updated_at"] = now_iso

    if intake_dir is not None:
        from intake_toc_and_context import process_intake

        intake_res = process_intake(p, src_id=entry["src_id"], intake_dir=intake_dir)
        sync_source_from_inventory(master, entry["src_id"], intake_res["inventory_path"])

    return entry


def resolve_ocr_or_vision(
    master: dict[str, Any],
    src_id: str,
    *,
    resolved_pages: list[int] | None = None,
    vision_ev_id: str | None = None,
    intake_dir: Path | str | None = None,
    inventory_path: Path | str | None = None,
) -> dict[str, Any]:
    """Record verified OCR/Vision resolution for scan-only PDF pages or PENDING_VISION images."""
    entry = _find_source(master, src_id)
    if vision_ev_id is not None:
        known_ev_ids = {str(e.get("ev_id")) for e in master.get("evidence", [])}
        if vision_ev_id not in known_ev_ids:
            raise ValueError(f"Vision evidence ID {vision_ev_id!r} not found in master['evidence']")

    inv_p: Path | None = None
    if inventory_path is not None:
        inv_p = Path(inventory_path)
    elif entry.get("inventory_path"):
        inv_p = Path(entry["inventory_path"])
    elif intake_dir is not None:
        cand = Path(intake_dir) / f"{src_id}_inventory.json"
        if cand.is_file():
            inv_p = cand

    if inv_p is not None and inv_p.is_file():
        inv = json.loads(inv_p.read_text(encoding="utf-8"))
        if resolved_pages:
            ocr_res = set(int(x) for x in inv.get("ocr_resolved_pages", []))
            ocr_res.update(int(x) for x in resolved_pages)
            inv["ocr_resolved_pages"] = sorted(ocr_res)
        if vision_ev_id is not None:
            ev_list = list(inv.get("vision_resolved_ev_ids", []))
            if vision_ev_id not in ev_list:
                ev_list.append(vision_ev_id)
            inv["vision_resolved_ev_ids"] = ev_list
            inv["pending_vision"] = False
            req_ids = list(inv.get("required_unit_ids", []))
            if req_ids == ["image:frame_1"]:
                inv["consumed_unit_ids"] = ["image:frame_1"]
                inv["scan_coverage"] = 1.0
                if inv.get("status") == "PENDING_VISION":
                    inv["status"] = "READ_100PCT_PENDING_VERIFY"
        inv["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
        inv_p.write_text(json.dumps(inv, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        return sync_source_from_inventory(master, src_id, inv_p)

    if resolved_pages:
        cur_res = set(int(x) for x in entry.get("ocr_resolved_pages", []))
        cur_res.update(int(x) for x in resolved_pages)
        entry["ocr_resolved_pages"] = sorted(cur_res)
    if vision_ev_id is not None:
        ev_list = list(entry.get("vision_resolved_ev_ids", []))
        if vision_ev_id not in ev_list:
            ev_list.append(vision_ev_id)
        entry["vision_resolved_ev_ids"] = ev_list
        entry["pending_vision"] = False
    master["updated_at"] = datetime.now(timezone.utc).isoformat()
    return entry


def mark_source_complete(
    master: dict[str, Any],
    src_id: str,
    *,
    intake_dir: Path | str = DEFAULT_INTAKE_DIR,
    inventory_path: Path | str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Deterministically verify 100% coverage & numeric fidelity before marking PROCESSED_100PCT."""
    entry = _find_source(master, src_id)
    inv_p = (
        Path(inventory_path)
        if inventory_path is not None
        else (Path(entry["inventory_path"]) if entry.get("inventory_path") else Path(intake_dir) / f"{src_id}_inventory.json")
    )

    if not inv_p.is_file():
        if force:
            entry["status"] = "PROCESSED_100PCT"
            entry["scan_coverage"] = 1.0
            master["updated_at"] = datetime.now(timezone.utc).isoformat()
            return entry
        entry["status"] = "PARTIAL"
        raise ValueError(
            f"Cannot mark {src_id} PROCESSED_100PCT without intake inventory JSON ({inv_p}). "
            "Run intake_toc_and_context.py and verify_fidelity.py first."
        )

    from verify_fidelity import verify_intake_fidelity

    sync_source_from_inventory(master, src_id, inv_p)
    verdict = verify_intake_fidelity(inv_p)
    entry["scan_coverage"] = float(verdict["scan_coverage"])
    entry["fidelity_verified"] = bool(verdict["intake_integrity_ok"])

    failures: list[str] = []
    if not verdict["nul_bytes_ok"]:
        failures.append("NUL bytes detected in clean Markdown")
    if not verdict["numeric_invariants_ok"]:
        failures.append(
            f"numeric_invariants_ok=False (missing={verdict['missing_numbers']}, spurious={verdict['spurious_numbers']})"
        )
    if not verdict["nav_pointers_ok"]:
        failures.append(f"nav_pointers_ok=False ({verdict['pointer_errors']})")
    if verdict["scan_coverage"] < 1.0 or verdict["unconsumed_unit_ids"]:
        failures.append(
            f"scan_coverage={verdict['scan_coverage']} < 1.0 (unconsumed={verdict['unconsumed_unit_ids']})"
        )
    if verdict["unaddressed_ghost_pages"]:
        failures.append(f"unaddressed ghost_pages={verdict['unaddressed_ghost_pages']}")
    if verdict["unresolved_ocr_pages"]:
        failures.append(f"unresolved ocr_required_pages={verdict['unresolved_ocr_pages']}")
    if verdict["pending_vision"]:
        failures.append("pending_vision=True (awaiting 8d-multimodal-vision-inspector VISUAL_OBSERVATION)")

    if failures and not force:
        entry["status"] = "PARTIAL"
        master["updated_at"] = datetime.now(timezone.utc).isoformat()
        raise ValueError(f"Hard 100% Coverage Gate refused PROCESSED_100PCT for {src_id}: " + "; ".join(failures))

    inv = json.loads(inv_p.read_text(encoding="utf-8"))
    inv["status"] = "PROCESSED_100PCT"
    inv["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    inv_p.write_text(json.dumps(inv, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    entry["status"] = "PROCESSED_100PCT"
    entry["completed_at"] = datetime.now(timezone.utc).isoformat()
    master["updated_at"] = entry["completed_at"]
    return entry


def log_user_input(
    master: dict[str, Any],
    turn_id: str | int,
    raw_text: str,
    input_kind: str = "chat_message",
    discipline_hint: str | None = None,
) -> dict[str, Any]:
    """Archive a raw user chat message or structured input in user_inputs_ledger as PENDING."""
    cleaned = str(raw_text or "").replace("\x00", "").strip()
    if not cleaned:
        raise ValueError("raw_text for log_user_input must be non-empty")

    ledger = master.setdefault("user_inputs_ledger", [])
    digest = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()
    item = {
        "inp_id": f"INP-{len(ledger) + 1:03d}",
        "turn_id": str(turn_id),
        "timestamp_utc": now_iso,
        "sha256": digest,
        "input_kind": input_kind,
        "discipline_hint": discipline_hint,
        "raw_text": cleaned,
        "extracted_numbers": extract_numeric_tokens(cleaned),
        "status": "PENDING",
        "linked_ev_ids": [],
        "resolution_note": "",
    }
    ledger.append(item)
    master["updated_at"] = now_iso
    return item


def mark_user_input_consumed(
    master: dict[str, Any],
    inp_id: str,
    linked_ev_ids: list[str] | None,
    resolution_note: str = "",
) -> dict[str, Any]:
    """Mark a user_inputs_ledger entry CONSUMED_100PCT after verifying linked evidence IDs exist."""
    ledger = master.get("user_inputs_ledger", [])
    target = next((x for x in ledger if x.get("inp_id") == inp_id), None)
    if target is None:
        raise KeyError(f"User input ID {inp_id!r} not found in user_inputs_ledger")

    ev_ids = [str(e).strip() for e in (linked_ev_ids or []) if str(e).strip()]
    note = str(resolution_note or "").strip()

    known_ids = {str(e.get("ev_id")) for e in master.get("evidence", []) if e.get("ev_id")} | {
        str(s.get("src_id")) for s in master.get("sources_manifest", []) if s.get("src_id")
    }

    if ev_ids:
        unknown = [eid for eid in ev_ids if eid not in known_ids]
        if unknown:
            raise ValueError(
                f"Cannot mark {inp_id} CONSUMED_100PCT: unknown linked_ev_ids {unknown} "
                f"(known evidence/source IDs: {sorted(known_ids)})"
            )
    else:
        if len(note) < 10:
            raise ValueError(
                f"Cannot mark {inp_id} CONSUMED_100PCT without linked_ev_ids unless an explicit "
                "procedural/control resolution_note (>= 10 chars) is provided."
            )

    now_iso = datetime.now(timezone.utc).isoformat()
    target["linked_ev_ids"] = ev_ids
    target["resolution_note"] = note
    target["status"] = "CONSUMED_100PCT"
    target["consumed_at_utc"] = now_iso
    master["updated_at"] = now_iso
    return target


def compute_context_coverage_summary(master: dict[str, Any]) -> dict[str, Any]:
    """Compute exact 100% file, unit/page, and user-input context coverage metrics."""
    sources = master.get("sources_manifest", [])
    ledger = master.get("user_inputs_ledger", [])

    total_files = len(sources)
    complete_files = sum(
        1 for s in sources if s.get("status") == "PROCESSED_100PCT" and float(s.get("scan_coverage", 0.0)) >= 1.0
    )
    pct_files = int(round((complete_files / total_files) * 100)) if total_files else 100

    total_units = 0
    consumed_units = 0
    open_ocr_or_vision = 0
    for s in sources:
        req = list(s.get("required_unit_ids", []))
        con = set(s.get("consumed_unit_ids", []))
        if req:
            total_units += len(req)
            consumed_units += len(set(req) & con)
        elif s.get("status") == "PROCESSED_100PCT":
            total_units += 1
            consumed_units += 1
        else:
            total_units += 1

        ocr_req = set(int(x) for x in s.get("ocr_required_pages", []))
        ocr_res = set(int(x) for x in s.get("ocr_resolved_pages", []))
        open_ocr_or_vision += len(ocr_req - ocr_res)
        if s.get("pending_vision", False):
            open_ocr_or_vision += 1

    total_inputs = len(ledger)
    consumed_inputs = sum(1 for x in ledger if x.get("status") == "CONSUMED_100PCT")

    open_gaps = (total_files - complete_files) + open_ocr_or_vision + (total_inputs - consumed_inputs)
    return {
        "files_complete": complete_files,
        "files_total": total_files,
        "files_pct": pct_files,
        "units_consumed": consumed_units,
        "units_total": total_units,
        "user_inputs_consumed": consumed_inputs,
        "user_inputs_total": total_inputs,
        "open_ocr_or_vision": open_ocr_or_vision,
        "open_gaps": open_gaps,
    }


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
    """Run deterministic automotive 8D quality, compliance & 100% context coverage gates."""
    hard_stops: list[dict[str, str]] = []
    soft_warnings: list[dict[str, str]] = []

    for src in master.get("sources_manifest", []):
        sid = str(src.get("src_id", "SRC-???"))
        fname = str(src.get("filename", ""))
        st = str(src.get("status", "REGISTERED"))
        cov = float(src.get("scan_coverage", 0.0) or 0.0)
        if st != "PROCESSED_100PCT" or cov < 1.0:
            hard_stops.append(
                {
                    "gate": "INTAKE_SOURCE_INCOMPLETE",
                    "severity": "CRITICAL",
                    "message": (
                        f"Source {sid} ({fname}) is not 100% processed "
                        f"(status={st}, scan_coverage={cov:.2f} < 1.00)."
                    ),
                }
            )
        ocr_req = set(int(x) for x in src.get("ocr_required_pages", []))
        ocr_res = set(int(x) for x in src.get("ocr_resolved_pages", []))
        unresolved_ocr = sorted(ocr_req - ocr_res)
        if unresolved_ocr or src.get("pending_vision", False):
            hard_stops.append(
                {
                    "gate": "INTAKE_OCR_OR_VISION_OPEN",
                    "severity": "CRITICAL",
                    "message": (
                        f"Source {sid} ({fname}) has unresolved OCR/Vision items "
                        f"(ocr_pages={unresolved_ocr}, pending_vision={bool(src.get('pending_vision', False))})."
                    ),
                }
            )

    for inp in master.get("user_inputs_ledger", []):
        if inp.get("status") != "CONSUMED_100PCT":
            hard_stops.append(
                {
                    "gate": "USER_INPUT_UNCONSUMED",
                    "severity": "CRITICAL",
                    "message": (
                        f"User input {inp.get('inp_id')} (turn={inp.get('turn_id')}) has status="
                        f"{inp.get('status')} instead of CONSUMED_100PCT."
                    ),
                }
            )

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
                "severity": "CRITICAL",
                "message": "Containment quantities must never be negative.",
            }
        )
    elif (suspect > 0 or accounted > 0) and accounted != suspect:
        hard_stops.append(
            {
                "gate": "D3_MASS_BALANCE",
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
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
                "severity": "CRITICAL",
                "message": "D8 sign-off cannot be marked APPROVED while open Hard Stops remain.",
            }
        )

    return {
        "audit_passed": len(hard_stops) == 0,
        "hard_stops": hard_stops,
        "soft_warnings": soft_warnings,
        "six_m_status": six_m,
        "context_coverage": compute_context_coverage_summary(master),
    }


def render_case_briefing_md(master: dict[str, Any]) -> str:
    """Render concise <=150-word 30-second resumption briefing for /mnt/data/case_briefing.md."""
    clocks = master.get("clocks", {})
    sources = master.get("sources_manifest", [])
    ev_list = master.get("evidence", [])
    audit = audit_case(master)
    cov = audit["context_coverage"]
    esc = master.get("current_escalation")

    lines = [
        f"# 30-Second Case Briefing - {master.get('case_id', 'UNKNOWN')}",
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
        f"- **100% Context Coverage:** Files: {cov['files_complete']}/{cov['files_total']} [{cov['files_pct']}%] | "
        f"Units/Pages: {cov['units_consumed']}/{cov['units_total']} | "
        f"User Inputs: {cov['user_inputs_consumed']}/{cov['user_inputs_total']} | "
        f"Open Gaps: {cov['open_gaps']}"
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


render_markdown = render_case_briefing_md


def export_case_xml(master: dict[str, Any], out_path: Path | str | None = None) -> str:
    """Export QDX-aligned structured XML summary of the active case."""
    root = ET.Element("QDXCaseRecord", schemaVersion=str(master.get("schema_version", "4.1")))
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
        s_el = ET.SubElement(
            sources_el,
            "Source",
            id=str(src.get("src_id", "")),
            status=str(src.get("status", "REGISTERED")),
        )
        ET.SubElement(s_el, "Filename").text = str(src.get("filename", ""))
        ET.SubElement(s_el, "SHA256").text = str(src.get("sha256", ""))
        ET.SubElement(s_el, "ScanCoverage").text = str(src.get("scan_coverage", 0.0))

    inputs_el = ET.SubElement(root, "UserInputsLedger")
    for inp in master.get("user_inputs_ledger", []):
        i_el = ET.SubElement(
            inputs_el,
            "UserInput",
            id=str(inp.get("inp_id", "")),
            status=str(inp.get("status", "PENDING")),
        )
        ET.SubElement(i_el, "TurnId").text = str(inp.get("turn_id", ""))
        ET.SubElement(i_el, "SHA256").text = str(inp.get("sha256", ""))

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

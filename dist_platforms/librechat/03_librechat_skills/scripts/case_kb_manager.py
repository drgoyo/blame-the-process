"""Deterministic active-case knowledge base, 100% context coverage, causal status, 3-step context gate,
multimodal-safe subagent handoff & Case_Backup_Handoff.md rehydration manager.

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUTHOR = "drgoyo"
LICENSE = "MIT"

SIX_M_KEYS: tuple[str, ...] = (
    "Man",
    "Machine",
    "Method",
    "Material",
    "Measurement",
    "Milieu",
)

VALID_CLAIM_TYPES = ("OBSERVATION", "SOURCE_STATEMENT", "HYPOTHESIS", "UNKNOWN")
VALID_D4_CAUSE_STATUSES = ("REVIEW", "VERIFIED", "CONFIRMED_BY_TEST", "REJECTED_BY_DATA")
VALID_ACTION_STATUSES = ("PROPOSED", "REPORTED", "IMPLEMENTED", "VERIFIED")

CASE_BACKUP_BANNER = (
    "> **INTERNAL CASE BACKUP & CONTINUE-IN-OTHER-AGENT SUMMARY (DO NOT DISTRIBUTE TO EXTERNAL CUSTOMERS)**"
)
SNAPSHOT_START_TAG = "<!-- CASE_KB_SNAPSHOT_START -->"
SNAPSHOT_END_TAG = "<!-- CASE_KB_SNAPSHOT_END -->"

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
DATA_URI_IMAGE_RE = re.compile(r"data:(?:image|application|audio|video)/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]*", re.I)
BINARY_PATH_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tiff", ".pdf", ".xlsx", ".docx", ".zip"})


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
    """Initialize a fresh case_kb_master.json dictionary (v1.5.0 schema)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": "4.5",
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
        "calculations_log": [],
        "actions_ledger": [],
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
            "clean_point_marking": "",
            "text": "",
        },
        "d4_root_cause": {
            "rco_technical": "",
            "rco_systemic": "",
            "rce_technical": "",
            "rce_systemic": "",
            "escape_cp_reference": "",
            "verified": False,
            "causes": [],
            "rejected_hypotheses": [],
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
            "fmea_revision": "",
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


def register_evidence(
    master: dict[str, Any],
    *,
    summary: str,
    src_id: str | None = None,
    locator: str = "turn",
    claim_type: str = "OBSERVATION",
    verification_status: str = "VERIFIED",
) -> dict[str, Any]:
    """Register an evidence item with explicit `claim_type` (`OBSERVATION | SOURCE_STATEMENT | HYPOTHESIS | UNKNOWN`)."""
    ctype = str(claim_type or "OBSERVATION").strip().upper()
    if ctype not in VALID_CLAIM_TYPES:
        raise ValueError(f"Invalid claim_type {claim_type!r}; expected one of {VALID_CLAIM_TYPES}")
    ev_list = master.setdefault("evidence", [])
    ev_id = f"EV-{len(ev_list) + 1:03d}"
    eff_status = "HYPOTHESIS" if ctype == "HYPOTHESIS" and verification_status == "VERIFIED" else verification_status
    item = {
        "ev_id": ev_id,
        "src_id": src_id,
        "locator": locator,
        "claim_type": ctype,
        "verification_status": eff_status,
        "summary": str(summary).strip(),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    ev_list.append(item)
    master["updated_at"] = item["created_at_utc"]
    return item


def register_d4_cause(
    master: dict[str, Any],
    *,
    cause: str,
    branch: str = "Machine",
    leg: str = "RCO",
    status: str = "REVIEW",
    test_evidence_refs: list[str] | None = None,
    refuting_evidence_refs: list[str] | None = None,
) -> dict[str, Any]:
    """Register a D4 candidate cause enforcing empirical `test_evidence_refs` for `CONFIRMED_BY_TEST`."""
    st = str(status or "REVIEW").strip().upper()
    if st not in VALID_D4_CAUSE_STATUSES:
        raise ValueError(f"Invalid D4 cause status {status!r}; expected one of {VALID_D4_CAUSE_STATUSES}")

    known_refs = (
        {str(e.get("ev_id")) for e in master.get("evidence", []) if e.get("ev_id")}
        | {str(s.get("src_id")) for s in master.get("sources_manifest", []) if s.get("src_id")}
        | {str(i.get("inp_id")) for i in master.get("user_inputs_ledger", []) if i.get("inp_id")}
        | {str(c.get("calc_id")) for c in master.get("calculations_log", []) if c.get("calc_id")}
    )

    t_refs = [str(r).strip() for r in (test_evidence_refs or []) if str(r).strip()]
    r_refs = [str(r).strip() for r in (refuting_evidence_refs or []) if str(r).strip()]

    if st == "CONFIRMED_BY_TEST":
        if not t_refs:
            raise ValueError("CONFIRMED_BY_TEST requires at least one empirical test_evidence_refs ID.")
        missing_t = [r for r in t_refs if r not in known_refs]
        if missing_t:
            raise ValueError(f"CONFIRMED_BY_TEST references unknown IDs {missing_t}; known={sorted(known_refs)}")

    if st == "REJECTED_BY_DATA" and not r_refs:
        raise ValueError("REJECTED_BY_DATA requires at least one refuting_evidence_refs ID.")

    fb_check = "Y" if st == "CONFIRMED_BY_TEST" else ("N" if st == "REJECTED_BY_DATA" else "?")
    entry = {
        "cause_id": f"CAUSE-{len(master.setdefault('d4_root_cause', {}).setdefault('causes', [])) + 1:03d}",
        "cause": str(cause).strip(),
        "branch": branch,
        "leg": leg.upper(),
        "status": st,
        "fb_check": fb_check,
        "test_evidence_refs": t_refs,
        "refuting_evidence_refs": r_refs,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    master["d4_root_cause"]["causes"].append(entry)
    if st == "REJECTED_BY_DATA":
        master["d4_root_cause"].setdefault("rejected_hypotheses", []).append(entry)
    if branch in master.setdefault("ishikawa_6m", {}):
        master["ishikawa_6m"][branch].append(
            {
                "cause": entry["cause"],
                "status": st,
                "verified": fb_check,
                "evidence_coverage": "HIGH" if st in {"CONFIRMED_BY_TEST", "REJECTED_BY_DATA"} else "MEDIUM",
                "ev_id": ", ".join(t_refs or r_refs),
            }
        )
    master["updated_at"] = entry["updated_at_utc"]
    return entry


def register_action_item(
    master: dict[str, Any],
    *,
    discipline: str,
    description: str,
    status: str = "PROPOSED",
    owner: str = "Lead Quality Engineer",
    due_date: str = "[MISSING INPUT]",
    evidence_ref: str = "",
) -> dict[str, Any]:
    """Track action maturity (`PROPOSED -> REPORTED -> IMPLEMENTED -> VERIFIED`)."""
    st = str(status or "PROPOSED").strip().upper()
    if st not in VALID_ACTION_STATUSES:
        raise ValueError(f"Invalid action status {status!r}; expected one of {VALID_ACTION_STATUSES}")
    ledger = master.setdefault("actions_ledger", [])
    item = {
        "action_id": f"ACT-{len(ledger) + 1:03d}",
        "discipline": str(discipline).upper(),
        "description": str(description).strip(),
        "status": st,
        "owner": owner,
        "due_date": due_date,
        "evidence_ref": evidence_ref,
    }
    ledger.append(item)
    master["updated_at"] = datetime.now(timezone.utc).isoformat()
    return item


def project_d6_implemented_actions(master: dict[str, Any]) -> dict[str, Any]:
    """Filter actions for D6 export: strictly block `PROPOSED` ideas from appearing as completed D6 validations."""
    actions = [a for a in master.get("actions_ledger", []) if str(a.get("discipline", "")).upper() in {"D5", "D6"}]
    eligible = [a for a in actions if str(a.get("status", "")).upper() in {"IMPLEMENTED", "VERIFIED"}]
    blocked_proposed = [a for a in actions if str(a.get("status", "")).upper() == "PROPOSED"]
    return {
        "eligible_d6_actions": eligible,
        "blocked_proposed_actions": blocked_proposed,
        "d6_export_allowed": len(blocked_proposed) == 0 or len(eligible) > 0,
        "summary_text": "; ".join(f"{a['description']} [{a['status']}]" for a in eligible) or "[MISSING INPUT]",
    }


def build_context_understanding_gate(
    master: dict[str, Any],
    *,
    applicable_specs_summary: str = "Checked flat File Search KB (no part-specific internal spec required yet).",
    open_questions: list[str] | None = None,
    urgent_24h_d3: bool = False,
    ask_user_question_available: bool = True,
) -> dict[str, Any]:
    """Build 3-Step Context Understanding Gate (`Intake -> Spec Check -> 3-Line Mirror + ask_user_question`)."""
    cov = compute_context_coverage_summary(master)
    understood = (
        f"Case `{master.get('case_id', 'NEW')}` ({master.get('title', '[MISSING INPUT]')}), Phase `{master.get('current_discipline', 'D0')}`, "
        f"Files `{cov['files_complete']}/{cov['files_total']}`, User turns `{cov['user_inputs_consumed']}/{cov['user_inputs_total']}`."
    )
    contradictions = [
        e["summary"] for e in master.get("evidence", []) if "[CONTRADICTION]" in str(e.get("summary", ""))
    ]
    gaps_line = (
        f"Contradictions: {'; '.join(contradictions)}"
        if contradictions
        else (f"{cov['open_gaps']} open intake/context item(s)" if cov["open_gaps"] else "No open intake contradictions")
    )
    mirror_lines = [
        f"1. **Understood:** {understood}",
        f"2. **Applicable Technical Specs:** {applicable_specs_summary}",
        f"3. **Open Gaps / Contradictions:** {gaps_line}",
    ]
    bundled_qs = list(open_questions or ["Confirm scope & target Pre-8D container to proceed?"])[:3]
    options = [
        "Context confirmed — proceed with draft",
        "Add / correct a detail (free text)",
        "Not yet decidable / Leave open as [MISSING INPUT]",
    ]
    return {
        "gate": "INTAKE_CONTEXT_CONFIRMATION_GATE",
        "three_line_mirror_markdown": "\n".join(mirror_lines),
        "bundled_questions": bundled_qs,
        "ask_user_question_payload": (
            {
                "question": " ".join(bundled_qs),
                "options": options,
                "allow_free_text": True,
            }
            if ask_user_question_available
            else None
        ),
        "fallback_mode": None if ask_user_question_available else "INLINE_CHAT_BULLETS_FALLBACK",
        "urgent_24h_d3_non_blocking": bool(urgent_24h_d3),
        "blocks_urgent_d3": False,
    }


def _sanitize_text_only_handoff_value(val: Any, stripped_log: list[str], path_key: str = "root") -> Any:
    """Recursively strip binary/image/multimodal objects so text-only subagents never crash."""
    if val is None or isinstance(val, (bool, int, float)):
        return val
    if isinstance(val, (bytes, bytearray, memoryview)):
        stripped_log.append(f"{path_key}:bytes")
        return "[STRIPPED_BINARY_ATTACHMENT]"
    if isinstance(val, io.IOBase) or hasattr(val, "read"):
        stripped_log.append(f"{path_key}:stream")
        return "[STRIPPED_STREAM_ATTACHMENT]"
    if hasattr(val, "save") and hasattr(val, "size") and hasattr(val, "mode"):
        # PIL.Image duck-type check without importing PIL unconditionally
        stripped_log.append(f"{path_key}:pil_image")
        return "[STRIPPED_PIL_IMAGE]"
    if isinstance(val, Path):
        if val.suffix.lower() in BINARY_PATH_SUFFIXES:
            stripped_log.append(f"{path_key}:binary_path({val.name})")
            return f"[TEXT_REF_ONLY:{val.name}]"
        return val.name
    if isinstance(val, str):
        if DATA_URI_IMAGE_RE.fullmatch(val.strip()):
            stripped_log.append(f"{path_key}:base64_data_uri")
            return "[STRIPPED_BASE64_MEDIA_URI]"
        if DATA_URI_IMAGE_RE.search(val):
            stripped_log.append(f"{path_key}:inline_base64_data_uri")
            return DATA_URI_IMAGE_RE.sub("[STRIPPED_BASE64_MEDIA_URI]", val)
        return val
    if isinstance(val, (list, tuple)):
        out_list = []
        for idx, item in enumerate(val):
            san = _sanitize_text_only_handoff_value(item, stripped_log, f"{path_key}[{idx}]")
            if san not in {"[STRIPPED_BINARY_ATTACHMENT]", "[STRIPPED_STREAM_ATTACHMENT]", "[STRIPPED_PIL_IMAGE]", "[STRIPPED_BASE64_MEDIA_URI]"}:
                out_list.append(san)
        return out_list
    if isinstance(val, dict):
        out_dict: dict[str, Any] = {}
        for k, v in val.items():
            k_str = str(k)
            if k_str.lower() in {"attachments", "images", "image_bytes", "binary_payload", "files"}:
                stripped_log.append(f"{path_key}.{k_str}:attachment_field")
                continue
            out_dict[k_str] = _sanitize_text_only_handoff_value(v, stripped_log, f"{path_key}.{k_str}")
        return out_dict
    stripped_log.append(f"{path_key}:object({type(val).__name__})")
    return str(val)


def prepare_spec_research_request(
    *,
    request_id: str,
    objective: str,
    product_component: str,
    document_scope: str,
    questions: list[str],
    user_context: Any = "",
    exclusions: str = "Exclude unrelated product families and unapproved draft specs.",
    output_format: str = "Structured engineering summary with <= 10 [SPEC]/[DOC] references.",
    intended_use: str = "INTERNAL_D2_D4_D5_ENGINEERING_CHECK_ONLY",
    subagent_available: bool = True,
    extra_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Prepare canonical 9-field text-only handoff for `spec-research-subagent` (`share_files: False`, 0 image attachments)."""
    stripped_items: list[str] = []
    clean_context = _sanitize_text_only_handoff_value(user_context, stripped_items, "user_context")
    if extra_payload:
        _sanitize_text_only_handoff_value(extra_payload, stripped_items, "extra_payload")

    clean_questions = [
        str(_sanitize_text_only_handoff_value(q, stripped_items, f"questions[{i}]"))
        for i, q in enumerate(questions[:5])
    ]
    payload_9_fields = {
        "request_id": str(request_id).strip(),
        "objective": str(objective).strip(),
        "product_component": str(product_component).strip(),
        "document_scope": str(document_scope).strip(),
        "questions": clean_questions,
        "user_context": clean_context if isinstance(clean_context, str) else json.dumps(clean_context, ensure_ascii=True),
        "exclusions": str(exclusions).strip(),
        "output_format": str(output_format).strip(),
        "intended_use": str(intended_use).strip(),
    }
    if not subagent_available:
        return {
            "status": "UNAVAILABLE",
            "subagent_id": "spec-research-subagent",
            "share_files": False,
            "attachments_forwarded": False,
            "stripped_multimodal_items": stripped_items,
            "external_customer_report_auto_copy_allowed": False,
            "manual_request_template": payload_9_fields,
            "fallback_note": "Technical Specification Research Subagent is not bound; mark threshold `[MISSING INPUT]` or upload the relevant spec excerpt into `/mnt/data`.",
        }
    return {
        "status": "READY_TEXT_ONLY_HANDOFF",
        "subagent_id": "spec-research-subagent",
        "share_files": False,
        "attachments_forwarded": False,
        "stripped_multimodal_items": stripped_items,
        "external_customer_report_auto_copy_allowed": False,
        "handoff_payload": payload_9_fields,
    }


def build_versioned_artifact_path(
    output_dir: Path | str,
    case_id: str,
    stem_label: str,
    suffix: str,
    *,
    seed_bytes: bytes = b"",
    explicit_seq: int | None = None,
) -> tuple[Path, int, str]:
    """Generate collision-free `<case_id>_<stem_label>_v<seq:02d>_<sha8><suffix>` artifact path."""
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)
    safe_cid = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(case_id or "CASE")) or "CASE"
    safe_lbl = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(stem_label or "artifact")) or "artifact"
    suf = suffix if suffix.startswith(".") else f".{suffix}"

    if explicit_seq is not None:
        next_seq = max(1, int(explicit_seq))
    else:
        max_seq = 0
        prefix = f"{safe_cid}_{safe_lbl}_v"
        for existing in out_d.glob(f"{prefix}*_*{suf}"):
            tail = existing.stem[len(prefix) :]
            seq_str = tail.split("_", 1)[0]
            if seq_str.isdigit():
                max_seq = max(max_seq, int(seq_str))
        next_seq = max_seq + 1

    h = hashlib.sha256()
    h.update(f"{safe_cid}:{safe_lbl}:v{next_seq:02d}:".encode("utf-8"))
    h.update(seed_bytes)
    sha8 = h.hexdigest()[:8]
    return out_d / f"{safe_cid}_{safe_lbl}_v{next_seq:02d}_{sha8}{suf}", next_seq, sha8


def export_case_backup_handoff(
    case_kb: dict[str, Any],
    output_dir: Path | str,
    *,
    seq: int | None = None,
) -> Path:
    """Write separate `<case_id>_Case_Backup_Handoff_v<seq:02d>_<sha8>.md` for container resets & cross-agent continuation."""
    canonical_json = json.dumps(case_kb, indent=2, sort_keys=True, ensure_ascii=True)
    snapshot_sha256 = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    cid = str(case_kb.get("case_id") or "CASE")
    out_path, used_seq, _ = build_versioned_artifact_path(
        output_dir,
        cid,
        "Case_Backup_Handoff",
        ".md",
        seed_bytes=canonical_json.encode("utf-8"),
        explicit_seq=seq,
    )

    audit = audit_case(case_kb)
    cov = audit["context_coverage"]
    esc = case_kb.get("current_escalation") or {}
    esc_label = esc.get("escalation_level_label") or esc.get("escalation_tier") or "Not yet evaluated"
    d3 = case_kb.get("d3_containment", {}) or {}
    d4 = case_kb.get("d4_root_cause", {}) or {}
    d5 = case_kb.get("d5_corrective_actions", {}) or {}
    d6 = case_kb.get("d6_effectiveness", {}) or {}
    d7 = case_kb.get("d7_prevention", {}) or {}
    d8 = case_kb.get("d8_closure", {}) or {}

    ev_ids = [str(e.get("ev_id")) for e in case_kb.get("evidence", []) if e.get("ev_id")]
    calc_ids = [str(c.get("calc_id")) for c in case_kb.get("calculations_log", []) if c.get("calc_id")]
    inp_ids = [str(i.get("inp_id")) for i in case_kb.get("user_inputs_ledger", []) if i.get("inp_id")]
    rejected_list = d4.get("rejected_hypotheses", []) or []
    blocker_names = [h["gate"] for h in audit["hard_stops"]]

    # Part A.1: 5-Line 30s Resumption Card (strictly <= 150 words)
    card_lines = [
        f"1. **Case & Title:** `{cid}` — {str(case_kb.get('title') or '[MISSING INPUT]')[:90]} (`v{used_seq:02d}`)",
        f"2. **Discipline & Escalation:** Phase `{case_kb.get('current_discipline', 'D0')}` | Container `{case_kb.get('container_type', 'Full-8D')}` | Escalation `{esc_label}`",
        f"3. **Verified Core State:** Files `{cov['files_complete']}/{cov['files_total']}` | Evidence `{len(ev_ids)}` | D3 Clean Point `{d3.get('clean_point') or '[MISSING INPUT]'}`",
        f"4. **Open Blockers / Gaps:** {', '.join(blocker_names[:4]) if blocker_names else 'None (0 active hard stops)'}",
        f"5. **Recommended Next Step:** Advance `{case_kb.get('current_discipline', 'D0')}` verification and keep `[MISSING INPUT]` explicit.",
    ]

    rej_md = (
        "\n".join(f"  - `{r.get('cause', '')}` (refuted by `{', '.join(r.get('refuting_evidence_refs', []))}`)" for r in rejected_list)
        if rejected_list
        else "  - None recorded yet"
    )

    md_parts = [
        CASE_BACKUP_BANNER,
        "",
        f"# Case Backup & Continue-in-Other-Agent Handoff — `{cid}`",
        "",
        "## Part A.1 — 30-Second Resumption Card (<= 150 Words)",
        *card_lines,
        "",
        "## Part A.2 — Structured D0-D8 & Evidence Summary (Continue in Other Agent)",
        f"- **D3 Containment:** Suspect=`{d3.get('suspect_qty', 0)}`, OK=`{d3.get('sorted_ok', 0)}`, NOK=`{d3.get('sorted_nok', 0)}`, Clean Point=`{d3.get('clean_point') or '[MISSING INPUT]'}` | {d3.get('text') or '[MISSING INPUT]'}",
        f"- **D4 Root Cause (RCO / RCE):** RCO=`{d4.get('rco_technical') or '[MISSING INPUT]'}` (Systemic: `{d4.get('rco_systemic') or '[MISSING INPUT]'}`) | RCE=`{d4.get('rce_technical') or '[MISSING INPUT]'}` (Systemic: `{d4.get('rce_systemic') or '[MISSING INPUT]'}`)",
        "- **Excluded Dead-End Hypotheses (`REJECTED_BY_DATA`):**",
        rej_md,
        f"- **D5 / D6 / D7 / D8:** D5 Poka-Yoke=`{d5.get('poka_yoke_level') or '[MISSING INPUT]'}` | D6 Verified=`{d6.get('verified', False)}` (`{d6.get('evidence_summary') or '[MISSING INPUT]'}`) | D7 PFMEA=`{d7.get('pfmea_updated', False)}`, CP=`{d7.get('control_plan_updated', False)}` | D8 Sign-Off=`{d8.get('signoff', 'PENDING_HUMAN_REVIEW')}`",
        f"- **Registered Ledger IDs:** Evidence=`{', '.join(ev_ids) or 'None'}` | Calculations=`{', '.join(calc_ids) or 'None'}` | User Inputs=`{', '.join(inp_ids) or 'None'}`",
        "",
        "### System Instruction for Any External AI Agent (3-Line Contract)",
        "1. Rely exclusively on verified facts and IDs (`EV-xxx`, `CALC-xxx`, `INP-xxx`) documented in this handoff.",
        "2. Do NOT re-open empirically disproven `REJECTED_BY_DATA` paths without new physical test data, and never blame human/operator error as root cause.",
        "3. Keep every unknown field explicitly marked `[MISSING INPUT]` and require human sign-off (`PENDING_HUMAN_REVIEW`).",
        "",
        "## Part B — Lossless Machine-Readable Snapshot (`SHA-256` Verified)",
        f"- `snapshot_sha256`: `{snapshot_sha256}`",
        SNAPSHOT_START_TAG,
        "```json",
        canonical_json,
        "```",
        SNAPSHOT_END_TAG,
        "",
    ]

    tmp_p = out_path.with_name(f".{out_path.name}.tmp.{os.getpid()}")
    tmp_p.write_text("\n".join(md_parts), encoding="utf-8")
    os.replace(tmp_p, out_path)
    return out_path


def rehydrate_case_from_backup_or_xlsx(source_path: Path | str) -> dict[str, Any]:
    """Restore `case_kb_master` losslessly from `Case_Backup_Handoff.md`/`.json`, or via emergency fallback from a pure customer `.xlsx`."""
    p = Path(source_path)
    if not p.is_file():
        raise FileNotFoundError(f"Rehydration source not found: {p}")

    suf = p.suffix.lower()
    if suf == ".json":
        restored = json.loads(p.read_text(encoding="utf-8"))
        return {"rehydration_mode": "LOSSLESS_JSON", "fidelity": "100PCT_LOSSLESS", "case_kb": restored}

    if suf in {".md", ".txt"}:
        txt = p.read_text(encoding="utf-8")
        if SNAPSHOT_START_TAG not in txt or SNAPSHOT_END_TAG not in txt:
            raise ValueError(f"Backup Markdown {p.name} missing {SNAPSHOT_START_TAG}..{SNAPSHOT_END_TAG} block")
        sha_m = re.search(r"`snapshot_sha256`:\s*`([0-9a-f]{64})`", txt)
        block = txt.split(SNAPSHOT_START_TAG, 1)[1].split(SNAPSHOT_END_TAG, 1)[0]
        json_m = re.search(r"```json\s*(\{.*?\})\s*```", block, flags=re.S)
        raw_json = json_m.group(1) if json_m else block.strip()
        parsed = json.loads(raw_json)
        canonical_check = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=True)
        actual_sha = hashlib.sha256(canonical_check.encode("utf-8")).hexdigest()
        if sha_m and sha_m.group(1) != actual_sha:
            raise ValueError(f"Snapshot SHA-256 mismatch in {p.name}: expected {sha_m.group(1)}, computed {actual_sha}")
        return {
            "rehydration_mode": "LOSSLESS_BACKUP_HANDOFF_MD",
            "fidelity": "100PCT_LOSSLESS",
            "snapshot_sha256": actual_sha,
            "case_kb": parsed,
        }

    if suf == ".xlsx":
        import openpyxl

        wb = openpyxl.load_workbook(p, keep_vba=False, data_only=False)
        if "8D Report" not in wb.sheetnames:
            wb.close()
            raise ValueError(f"Workbook {p.name} does not contain an '8D Report' worksheet")
        ws1 = wb["8D Report"]

        def _c(coord: str) -> str:
            v = ws1[coord].value
            if v is None:
                return ""
            s = str(v).strip()
            return s[1:] if s.startswith("'") and len(s) > 1 and s[1] in "=+-@\t\r" else s

        # Recover any >900-char unabridged overflow full texts stored on Sheet 2 ('Attachments')
        overflow_by_field: dict[str, str] = {}
        if "Attachments" in wb.sheetnames:
            ws2 = wb["Attachments"]
            for row in ws2.iter_rows(values_only=True):
                for val in row:
                    if isinstance(val, str) and "OVERFLOW_FULL_TEXT::field=" in val:
                        tail = val.split("OVERFLOW_FULL_TEXT::field=", 1)[1]
                        if "::" in tail:
                            fkey, full_body = tail.split("::", 1)
                            overflow_by_field[fkey.strip()] = full_body.strip()

        def _pick_field(fkey: str, coord: str) -> str:
            if fkey in overflow_by_field:
                return overflow_by_field[fkey]
            raw_v = _c(coord)
            return re.sub(r"\n?\[see Attachment A\d+:.*?\]", "", raw_v).strip()

        cid = _c("G4") or _c("C4") or p.stem
        title = _c("C5") or "Rehydrated Customer 8D Case"
        kb = create_empty_case(cid, title)
        kb["rehydrated_from_customer_xlsx"] = p.name
        kb["current_discipline"] = "D4"
        kb["d1"] = {
            "champion": _pick_field("d1_team_lead", "C14"),
            "team_members": _pick_field("d1_team_members", "C15"),
        }
        kb["d2"] = {
            "customer_desc": _pick_field("d2_customer_problem", "C18"),
            "internal_analysis": _pick_field("d2_internal_analysis", "C19"),
            "quantities_msa": _pick_field("d2_quantities_msa", "C20"),
        }
        kb["d3_containment"]["text"] = _pick_field("d3_containment_actions", "C23")
        kb["d3_containment"]["clean_point"] = _pick_field("d3_clean_point", "C24")
        kb["d4_root_cause"]["rco_technical"] = _pick_field("d4_rco_technical", "C27")
        kb["d4_root_cause"]["rco_systemic"] = _pick_field("d4_rco_systemic", "C28")
        kb["d4_root_cause"]["rce_technical"] = _pick_field("d4_rce_technical", "C29")
        kb["d4_root_cause"]["rce_systemic"] = _pick_field("d4_rce_systemic", "C30")
        kb["d4_root_cause"]["verification_proof"] = _pick_field("d4_verification_proof", "C31")
        d5_occ = _pick_field("d5_pca_occurrence", "C34")
        d5_esc = _pick_field("d5_pca_escape", "C35")
        if d5_occ:
            kb["d5_corrective_actions"]["occurrence_pca"] = [d5_occ]
        if d5_esc:
            kb["d5_corrective_actions"]["escape_pca"] = [d5_esc]
        kb["d6_effectiveness"]["implementation_summary"] = _pick_field("d6_implementation", "C39")
        kb["d6_effectiveness"]["evidence_summary"] = _pick_field("d6_statistical_validation", "C40")
        kb["d6_effectiveness"]["d3_exit_date"] = _pick_field("d6_d3_exit_date", "G40")
        kb["d7_prevention"]["pfmea_cp_summary"] = _pick_field("d7_pfmea_cp_updates", "C43")
        kb["d7_prevention"]["read_across_summary"] = _pick_field("d7_read_across", "C44")
        kb["d8_closure"]["lessons_learned"] = _pick_field("d8_closure_recognition", "C47")
        wb.close()
        return {
            "rehydration_mode": "REHYDRATED_FROM_CUSTOMER_XLSX",
            "fidelity": "VISIBLE_CELLS_AND_SHEET2_OVERFLOW_RECOVERY",
            "overflow_fields_recovered": sorted(overflow_by_field.keys()),
            "case_kb": kb,
        }

    raise ValueError(f"Unsupported rehydration file format: {p.suffix}")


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
        hold_tag = " [PROVISIONAL / PRECAUTIONARY HOLD]" if esc.get("precautionary_hold") else ""
        lvl_disp = esc.get("escalation_level_label") or esc.get("escalation_tier", "UNKNOWN")
        lines.append(
            f"- **Escalation Tier:** `{lvl_disp}`{hold_tag} "
            f"(Severity={esc.get('severity') or esc.get('severity_level')}, A&B={esc.get('ab_rating')}, SLA={esc.get('required_sla')})"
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
    root = ET.Element("QDXCaseRecord", schemaVersion=str(master.get("schema_version", "4.5")))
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
    tmp_m = m_path.with_name(f".{m_path.name}.tmp.{os.getpid()}")
    tmp_m.write_text(json.dumps(master, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(tmp_m, m_path)

    if briefing_path is not None:
        b_path = Path(briefing_path)
        b_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_b = b_path.with_name(f".{b_path.name}.tmp.{os.getpid()}")
        tmp_b.write_text(render_case_briefing_md(master), encoding="utf-8")
        os.replace(tmp_b, b_path)

    return m_path

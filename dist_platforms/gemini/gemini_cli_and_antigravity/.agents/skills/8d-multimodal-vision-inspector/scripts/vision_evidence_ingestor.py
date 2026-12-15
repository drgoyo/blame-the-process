"""Deterministic multimodal vision evidence ingestor with strict observation/hypothesis guardrails.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from case_kb_manager import DEFAULT_BRIEFING_PATH, DEFAULT_MASTER_PATH, save_master, sha256_file

AUTHOR = "David Oertel"
LICENSE = "MIT"

VALID_MODALITIES: tuple[str, ...] = (
    "DAMAGE_PHOTO",
    "METALLOGRAPHY_MICROSECTION",
    "TECH_DRAWING_GDT",
    "SCHEMATIC_PROCESS_FLOW",
    "MEASUREMENT_PLOT",
)

VALID_KINDS: tuple[str, ...] = ("VISUAL_OBSERVATION", "DERIVED_HYPOTHESIS")

UNREADABLE_MARKER = "[UNREADABLE - MANUAL INSPECTION REQUIRED]"

SPECULATIVE_CAUSAL_RE = re.compile(
    r"\b("
    r"probably\s+caused\s+by|likely\s+caused\s+by|caused\s+by|due\s+to|"
    r"triggered\s+by|attributable\s+to|resulted\s+from|root\s+cause(\s+is)?|"
    r"operator\s+error|worker\s+error|human\s+error|negligence|assumed\s+failure\s+cause"
    r")\b",
    re.IGNORECASE,
)


def register_visual_source(
    master: dict[str, Any],
    image_path: Path | str,
    role: str = "visual_evidence",
) -> dict[str, Any]:
    """Register visual artifact in sources_manifest (real SHA-256 on disk or deterministic fallback)."""
    p = Path(image_path)
    manifest = master.setdefault("sources_manifest", [])
    now_iso = datetime.now(timezone.utc).isoformat()

    if p.exists():
        digest = sha256_file(p)
        status = "REGISTERED"
        size_bytes = p.stat().st_size
    else:
        digest = hashlib.sha256(f"{p.name}|{role}|METADATA_ONLY".encode("utf-8")).hexdigest()
        status = "METADATA_ONLY_PENDING_FILE"
        size_bytes = 0

    for existing in manifest:
        if existing.get("sha256") == digest and existing.get("filename") == p.name:
            existing["role"] = role
            existing["status"] = status
            return existing

    entry = {
        "src_id": f"SRC-{len(manifest) + 1:03d}",
        "filename": p.name,
        "path": str(p),
        "extension": p.suffix.lower(),
        "size_bytes": size_bytes,
        "sha256": digest,
        "role": role,
        "status": status,
        "ingested_at": now_iso,
    }
    manifest.append(entry)
    master["updated_at"] = now_iso
    return entry


def add_vision_evidence(
    master: dict[str, Any],
    *,
    src_id: str,
    modality: str,
    evidence_kind: str,
    summary: str,
    verification_status: str | None = None,
    scale_present: bool = True,
    unreadable_items: list[str] | None = None,
    derived_from_ev_ids: list[str] | None = None,
    verification_required: str | None = None,
    diagram_graph: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a strictly validated visual observation or derived hypothesis to master['evidence']."""
    if modality not in VALID_MODALITIES:
        raise ValueError(f"Invalid modality '{modality}'. Expected one of {VALID_MODALITIES}.")
    if evidence_kind not in VALID_KINDS:
        raise ValueError(f"Invalid evidence_kind '{evidence_kind}'. Expected one of {VALID_KINDS}.")

    manifest_ids = {s.get("src_id") for s in master.get("sources_manifest", [])}
    if src_id not in manifest_ids:
        raise ValueError(f"Unknown src_id '{src_id}'. Register visual source first.")

    existing_ev = master.setdefault("evidence", [])

    if evidence_kind == "VISUAL_OBSERVATION":
        if SPECULATIVE_CAUSAL_RE.search(summary):
            raise ValueError(
                "VISUAL_OBSERVATION must not contain speculative causal claims "
                "(e.g., 'probably caused by', 'caused by', 'root cause is', 'operator error'). "
                "Record strictly visible findings here and create a separate DERIVED_HYPOTHESIS."
            )
        resolved_status = verification_status or "VERIFIED"
        if resolved_status != "VERIFIED":
            raise ValueError(
                f"VISUAL_OBSERVATION must always have status 'VERIFIED' (got {resolved_status!r})."
            )
    else:
        # DERIVED_HYPOTHESIS strict guardrails
        if verification_status == "VERIFIED":
            raise ValueError("DERIVED_HYPOTHESIS cannot be stored directly as 'VERIFIED'.")
        resolved_status = verification_status or "HYPOTHESIS"
        deps = list(derived_from_ev_ids or [])
        if not deps:
            raise ValueError("DERIVED_HYPOTHESIS requires non-empty derived_from_ev_ids.")
        obs_ids = {
            e.get("ev_id")
            for e in existing_ev
            if e.get("evidence_kind") == "VISUAL_OBSERVATION"
        }
        unknown_deps = [d for d in deps if d not in obs_ids]
        if unknown_deps:
            raise ValueError(
                f"derived_from_ev_ids references unknown/non-observation EV IDs: {unknown_deps}"
            )
        if not (verification_required and verification_required.strip()):
            raise ValueError("DERIVED_HYPOTHESIS requires a concrete verification_required test.")

    formatted_unreadable = [
        item if UNREADABLE_MARKER in item else f"{UNREADABLE_MARKER} {item}"
        for item in (unreadable_items or [])
    ]

    ev_id = f"EV-{len(existing_ev) + 1:03d}"
    entry: dict[str, Any] = {
        "ev_id": ev_id,
        "src_id": src_id,
        "modality": modality,
        "evidence_kind": evidence_kind,
        "verification_status": resolved_status,
        "summary": summary.strip(),
        "scale_present": bool(scale_present),
        "unreadable_items": formatted_unreadable,
        "derived_from_ev_ids": list(derived_from_ev_ids or []),
        "verification_required": verification_required or "",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    if diagram_graph is not None:
        entry["diagram_graph"] = diagram_graph

    existing_ev.append(entry)
    master["updated_at"] = entry["recorded_at"]
    return entry


def _sanitize_mermaid_label(raw: Any, max_len: int = 44) -> str:
    clean = " ".join(str(raw).replace('"', "'").replace("<", "(").replace(">", ")").replace("\n", " ").split())
    if len(clean) > max_len:
        clean = clean[: max_len - 3].rstrip() + "..."
    return clean


def render_diagram_graph_mermaid(diagram_graph: dict[str, Any]) -> str:
    """Render schematic/process-flow JSON graph as clean Mermaid flowchart highlighting escape points."""
    lines = ["flowchart LR"]
    nodes = diagram_graph.get("nodes", [])
    edges = diagram_graph.get("edges", [])
    escape_ids = set(diagram_graph.get("escape_points", []))

    for node in nodes:
        nid = _sanitize_mermaid_label(node["id"], 24).replace(" ", "_")
        raw_lbl = str(node["label"])
        if node["id"] in escape_ids or nid in escape_ids:
            label = _sanitize_mermaid_label(f"Escape Point: {raw_lbl}", 44)
            lines.append(f'  {nid}["{label}"]')
            lines.append(f"  style {nid} fill:#FBE9E7,stroke:#C62828,color:#1F2937")
        else:
            label = _sanitize_mermaid_label(raw_lbl, 44)
            lines.append(f'  {nid}["{label}"]')
            lines.append(f"  style {nid} fill:#F4F6F8,stroke:#59788E,color:#253746")

    for edge in edges:
        src = _sanitize_mermaid_label(edge["from"], 24).replace(" ", "_")
        dst = _sanitize_mermaid_label(edge["to"], 24).replace(" ", "_")
        lbl = _sanitize_mermaid_label(edge.get("label", ""), 44).strip()
        if lbl:
            lines.append(f'  {src} -->|"{lbl}"| {dst}')
        else:
            lines.append(f"  {src} --> {dst}")

    return "\n".join(lines) + "\n"


def render_vision_briefing_section(master: dict[str, Any]) -> str:
    """Render concise English summary of registered visual findings and hypotheses."""
    visual_evs = [
        e
        for e in master.get("evidence", [])
        if e.get("modality") in VALID_MODALITIES
    ]
    if not visual_evs:
        return "## Visual Evidence Summary\n- No visual evidence registered yet.\n"

    obs = [e for e in visual_evs if e.get("evidence_kind") == "VISUAL_OBSERVATION"]
    hyps = [e for e in visual_evs if e.get("evidence_kind") == "DERIVED_HYPOTHESIS"]
    lines = ["## Visual Evidence Summary"]
    for item in obs:
        scale_flag = "scale OK" if item.get("scale_present") else "NO SCALE"
        lines.append(
            f"- **{item['ev_id']} [VISUAL_OBSERVATION | {item['modality']} | {scale_flag}]:** {item['summary']}"
        )
        for u in item.get("unreadable_items", []):
            lines.append(f"  - {u}")
    for item in hyps:
        deps = ", ".join(item.get("derived_from_ev_ids", []))
        lines.append(
            f"- **{item['ev_id']} [DERIVED_HYPOTHESIS | {item['verification_status']} | from {deps}]:** "
            f"{item['summary']} (Verify via: {item.get('verification_required')})"
        )
    return "\n".join(lines) + "\n"


def persist_case_and_briefing(
    master: dict[str, Any],
    master_path: Path | str = DEFAULT_MASTER_PATH,
    briefing_path: Path | str | None = DEFAULT_BRIEFING_PATH,
) -> Path:
    """Save case_kb_master.json and append vision briefing block."""
    out = save_master(master, master_path=master_path, briefing_path=None)
    if briefing_path is not None:
        from case_kb_manager import render_case_briefing_md

        content = render_case_briefing_md(master) + "\n" + render_vision_briefing_section(master)
        b_path = Path(briefing_path)
        b_path.parent.mkdir(parents=True, exist_ok=True)
        b_path.write_text(content, encoding="utf-8")
    return out

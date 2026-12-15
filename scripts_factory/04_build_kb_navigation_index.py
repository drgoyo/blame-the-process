#!/usr/bin/env python3
"""Deterministically builds flat `dist_librechat/02_file_search_kb/00_kb_navigation_index.json`
and mirrors it to `dist_librechat/03_librechat_skills/references/kb_index.json` and `8d-case-core`.

Enforces Tier-1 before Tier-2 retrieval routing against RAG dilution in pgvector.
"""

from __future__ import annotations

__author__ = "drgoyo"
__license__ = "MIT"

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
KB_ROOT = WORKSPACE_ROOT / "dist_librechat" / "02_file_search_kb"
OUT_KB_INDEX = KB_ROOT / "00_kb_navigation_index.json"
MIRROR_CORE_INDEX = (
    WORKSPACE_ROOT
    / "dist_librechat"
    / "03_librechat_skills"
    / "skills"
    / "8d-case-core"
    / "references"
    / "kb_index.json"
)
SHARED_INDEX = (
    WORKSPACE_ROOT
    / "dist_librechat"
    / "03_librechat_skills"
    / "references"
    / "kb_index.json"
)

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
H1_RE = re.compile(r"(?m)^#\s+(.+?)\s*$")
H2_RE = re.compile(r"(?m)^##\s+(.+?)\s*$")


def infer_disciplines(rel_path: str, tags: list[str]) -> list[str]:
    joined = (rel_path + " " + " ".join(tags)).lower()
    discs: list[str] = []
    if any(k in joined for k in ("triage", "master-compendium", "risk", "pscr", "seven-tool", "escalation")):
        discs.extend(["Pre-8D", "D0"])
    if any(k in joined for k in ("triage", "vda-8d", "master-compendium", "tool-catalog")):
        discs.append("D1")
    if any(k in joined for k in ("ntf", "vision", "tool-catalog", "vda-8d", "customer-csr", "gage-rr")):
        discs.append("D2")
    if any(k in joined for k in ("two-clocks", "customer-csr", "vda-8d", "risk", "tool-catalog", "wording")):
        discs.append("D3")
    if any(k in joined for k in ("ishikawa", "5-why", "cqi-20", "vision", "vda-8d", "sixpack", "causal")):
        discs.append("D4")
    if any(k in joined for k in ("cqi-18", "poka-yoke", "vda-8d", "tool-catalog", "fmea-ap")):
        discs.append("D5")
    if any(k in joined for k in ("vda-8d", "tool-catalog", "sixpack", "causal")):
        discs.append("D6")
    if any(k in joined for k in ("lessons-learned", "cqi-18", "control-plan", "vda-8d", "vda-2-ppa")):
        discs.append("D7")
    if any(k in joined for k in ("lessons-learned", "vda-8d", "vda-6-3", "partner-ux", "wording", "handoff")):
        discs.append("D8")
    if any(k in joined for k in ("risk", "pscr", "5x5", "escalation")):
        discs.append("Risk-Assessment")
    if any(k in joined for k in ("partner-ux", "anti-sycophancy", "tisax", "eu-ai-act", "wording")):
        discs.append("Cross-Cutting")
    seen: set[str] = set()
    return [d for d in discs if not (d in seen or seen.add(d))] or ["Cross-Cutting"]


def infer_use_when(rel_path: str, title: str, tier: str) -> str:
    if rel_path.startswith("00_"):
        return "Always query first as compact Tier-1 operative reference for Triage, 3-Step Context Gate, 7 Tools, 11+3 Skills, Pure 2-Sheet Excel, Case Backup Handoff, and SPC 2026."
    if rel_path.startswith("11_"):
        return "Use for Pre-8D container selection (9 options), Two-Clocks Rule, 30s resumption, and L1-L4 routing."
    if rel_path.startswith("12_"):
        return "Use for D0-D8 engineering method selection, SPC 2026 calibration, and gate criteria."
    if rel_path.startswith("13_"):
        return "Use for routing across 7 native tools, 11 modular skills, 3 companion hooks, and optional spec-research-subagent."
    if rel_path.startswith("14_"):
        return "Use for D4 6M Ishikawa, 3-Legged 5-Why reverse logic, local Matplotlib Fishbone PNG fallback, and Multimodal Vision guardrails."
    if rel_path.startswith("15_"):
        return "Use for Minitab-equivalent 14-distribution ID, 3P boundary guard, Rule-1 anti-alert-fatigue default, 2026 SPC (.G/.Z & Cwk), and Crossed ANOVA Gage R&R."
    if rel_path.startswith("16_"):
        return "Use for claim_type, CONFIRMED_BY_TEST vs. VERIFIED (?), D6 PROPOSED lock, >900-char Excel Sheet-2 overflow, and separate Case_Backup_Handoff.md."
    if rel_path.startswith("22_"):
        return "Use for VDA Volume 8D 12-column Basic OK/NOK + Excellence % scoring and 21+ Customer SQE rejection triggers."
    if rel_path.startswith("27_"):
        return "Use for D5 3-level Poka-Yoke hierarchy, Red-Rabbit challenge parts, and bypass controls."
    if rel_path.startswith("28_"):
        return "Use for VDA 6.3:2023 P6/P7 scoring + (*) downgrade rules, AIAG-VDA AP H/M/L, Control Plan 2024, and VDA 2 PPA 2026."
    if rel_path.startswith("41_"):
        return "Use for generic customer portal SLAs, Zero-km vs. Field profiles, and Clock-1 interim submission governance."
    if rel_path.startswith("54_"):
        return "Use for deterministic 4-Level Complaint Escalation (Severity 1-4 x Internal A&B 1-3 -> Level 0-4), PSCR trigger, and 9-field Level >= 3 email draft."
    if rel_path.startswith("5"):
        return "Use for 4-module Risk Assessment v3.1, 5x5 scales, Wilson 95% lower bound, quantity separation, and PSCR triggers."
    if rel_path.startswith("63_"):
        return "Use for Customer SQE Wording Shield, rejection-trigger & Anti-AI prose scan, honesty-bound Systemic Reframing, and SOFT_NUDGE_UNLINKED_REF."
    if rel_path.startswith("6"):
        return "Use for Partner-not-Police UX, Anti-Tone-Bleed contrast anchors, Draft-First, and Evidence-Driven Anti-Sycophancy."
    return f"{tier}: Clean-room operational reference summary for {title}."


def main() -> int:
    subdirs = [p for p in KB_ROOT.iterdir() if p.is_dir()]
    if subdirs:
        raise RuntimeError(f"Subdirectories forbidden in flat KB: {subdirs}")

    md_files = sorted(KB_ROOT.glob("*.md"))
    documents: list[dict[str, Any]] = []
    router: dict[str, list[str]] = {}
    tier_counts = {"TIER_1_OPERATIVE": 0, "TIER_2_FULL_STANDARD": 0}

    for idx, path in enumerate(md_files, start=1):
        rel = path.name
        text = path.read_text(encoding="utf-8")
        fm_m = FRONTMATTER_RE.match(text)
        fm = yaml.safe_load(fm_m.group(1)) if fm_m else {}
        body = text[fm_m.end() :] if fm_m else text

        h1_m = H1_RE.search(body)
        title = h1_m.group(1).strip() if h1_m else path.stem
        h2_list = [m.group(1).strip() for m in H2_RE.finditer(body)]
        tags = list(fm.get("retrieval_tags") or [])
        standards = list(fm.get("standards") or [])
        tier = str(fm.get("tier") or "TIER_1_OPERATIVE")
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
        discs = infer_disciplines(rel, tags)
        doc_id = f"KB-{idx:02d}"
        for d in discs:
            router.setdefault(d, []).append(doc_id)

        documents.append(
            {
                "doc_id": doc_id,
                "path": rel,
                "title": title,
                "tier": tier,
                "standards": standards,
                "disciplines": discs,
                "char_count": len(text),
                "chunk_count": max(1, math.ceil(len(text) / 1400)),
                "use_when": infer_use_when(rel, title, tier),
                "section_toc": h2_list,
                "precision_queries": tags[:6],
            }
        )

    payload = {
        "schema_version": "2.5",
        "author": "drgoyo",
        "license": "MIT",
        "layout": "FLAT_SINGLE_FOLDER_NO_SUBDIRECTORIES",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_documents": len(documents),
        "tier_counts": tier_counts,
        "retrieval_strategy": {
            "primary_rule": "ALWAYS query TIER_1_OPERATIVE documents first using precision_queries before escalating to TIER_2_FULL_STANDARD to prevent RAG dilution in pgvector.",
            "active_case_files_rule": "NEVER evaluate active case uploads via File Search - always use Code Interpreter (/mnt/data/cases/<case_id>/case_kb_master.json).",
            "upload_rule": "Flat directory (0 subfolders): select all 25 files in 02_file_search_kb/ via multi-select in one upload step.",
            "chunk_size_target": 1500,
        },
        "quick_router_by_discipline": router,
        "documents": documents,
    }

    encoded = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    OUT_KB_INDEX.write_text(encoded, encoding="utf-8")
    if MIRROR_CORE_INDEX.parent.exists():
        MIRROR_CORE_INDEX.write_text(encoded, encoding="utf-8")
    SHARED_INDEX.parent.mkdir(parents=True, exist_ok=True)
    SHARED_INDEX.write_text(encoded, encoding="utf-8")
    print(
        f"[KB Index] Built flat {OUT_KB_INDEX.relative_to(WORKSPACE_ROOT)} "
        f"({len(documents)} docs: {tier_counts}, 0 subfolders) & mirrored to references/"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

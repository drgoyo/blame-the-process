#!/usr/bin/env python3
"""Deterministically builds `dist_librechat/02_file_search_kb/00_kb_navigation_index.json`
and mirrors it to `dist_librechat/03_librechat_skills/skills/8d-case-core/references/kb_index.json`.

Enforces Tier-1 before Tier-2 retrieval routing against RAG dilution in pgvector.
"""

from __future__ import annotations

__author__ = "David Oertel"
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

TIER_2_PATHS = (
    "02_vda_aiag_iatf_standards/01_",
    "02_vda_aiag_iatf_standards/03_",
    "02_vda_aiag_iatf_standards/04_",
    "02_vda_aiag_iatf_standards/05_",
    "02_vda_aiag_iatf_standards/06_",
    "03_oem_csr_and_compliance/02_",
)


def infer_tier(rel_path: str) -> str:
    if any(rel_path.startswith(pat) for pat in TIER_2_PATHS):
        return "TIER_2_FULL_STANDARD"
    return "TIER_1_OPERATIVE"


def infer_disciplines(rel_path: str, tags: list[str]) -> list[str]:
    joined = (rel_path + " " + " ".join(tags)).lower()
    discs: list[str] = []
    if any(k in joined for k in ("triage", "master-compendium", "risk", "pscr", "seven-tool", "escalation")):
        discs.extend(["Pre-8D", "D0"])
    if any(k in joined for k in ("triage", "vda-8d", "master-compendium", "tool-catalog")):
        discs.append("D1")
    if any(k in joined for k in ("ntf", "vision", "tool-catalog", "vda-8d", "oem-csr")):
        discs.append("D2")
    if any(k in joined for k in ("two-clocks", "oem-csr", "vda-8d", "risk", "tool-catalog")):
        discs.append("D3")
    if any(k in joined for k in ("ishikawa", "5-why", "cqi-20", "vision", "vda-8d")):
        discs.append("D4")
    if any(k in joined for k in ("cqi-18", "poka-yoke", "vda-8d", "tool-catalog", "fmea-ap")):
        discs.append("D5")
    if any(k in joined for k in ("vda-8d", "tool-catalog", "zero-llm-math")):
        discs.append("D6")
    if any(k in joined for k in ("lessons-learned", "cqi-18", "control-plan", "vda-8d", "vda-2-ppa")):
        discs.append("D7")
    if any(k in joined for k in ("lessons-learned", "vda-8d", "vda-6-3", "partner-ux")):
        discs.append("D8")
    if any(k in joined for k in ("risk", "pscr", "5x5")):
        discs.append("Risk-Assessment")
    if any(k in joined for k in ("partner-ux", "anti-sycophancy", "tisax", "eu-ai-act")):
        discs.append("Cross-Cutting")
    seen: set[str] = set()
    return [d for d in discs if not (d in seen or seen.add(d))] or ["Cross-Cutting"]


def infer_use_when(rel_path: str, title: str, tier: str) -> str:
    if "00_llm_master_compendium" in rel_path:
        return "Always query first as compact Tier-1 operative reference for Triage, 7 Tools, 10+3 Skills, 2-Sheet 8D, and 2026 standards."
    if "01_pre8d_triage" in rel_path:
        return "Use for Pre-8D container selection (9 options), Two-Clocks Rule, 30s resumption, and L1-L4 routing."
    if "02_d0_to_d8_automotive_tool_catalog" in rel_path:
        return "Use for D0-D8 engineering method selection and gate criteria."
    if "03_seven_tool_and_skill_orchestration" in rel_path:
        return "Use for routing across 7 native LibreChat tools, 10 own skills, 3 companion skills, and optional Internal Spec RAG."
    if "04_ishikawa_5why_mermaid_and_vision" in rel_path:
        return "Use for D4 6M Ishikawa, 3-Legged 5-Why reverse check, KT Is/Is-Not, Mermaid rules, and Multimodal Vision guardrails."
    if "02_vda_volume_8d_and_self_assessment" in rel_path:
        return "Use for VDA Volume 8D 12-column Basic OK/NOK + Excellence % scoring and 21 OEM SQE rejection triggers."
    if "07_aiag_cqi_18_error_proofing" in rel_path:
        return "Use for D5 3-level Poka-Yoke hierarchy, Red-Rabbit challenge parts, and bypass controls."
    if "08_vda_6_3_p6_p7" in rel_path:
        return "Use for VDA 6.3:2023 P6/P7 scoring + (*) downgrade rules, AIAG-VDA AP H/M/L, Control Plan 2024, and VDA 2 PPA 2026."
    if "03_oem_csr_and_compliance" in rel_path:
        return "Use for OEM portal SLAs, escalation thresholds, TISAX VDA ISA, EU AI Act, and OWASP LLM 2026 legal neutrality."
    if "04_risk_assessment_and_safety" in rel_path:
        return "Use for 4-module Risk Assessment v3.1, 5x5 scales, Wilson 95% lower bound, quantity separation, and PSCR triggers."
    if "05_ux_and_coaching_patterns" in rel_path:
        return "Use for Partner-not-Police UX, Draft-First, Concession Threshold, and Anti-Sycophancy coaching dialogues."
    return f"{tier}: Reference summary for {title}."


def main() -> int:
    md_files = sorted(KB_ROOT.rglob("*.md"))
    documents: list[dict[str, Any]] = []
    router: dict[str, list[str]] = {}
    tier_counts = {"TIER_1_OPERATIVE": 0, "TIER_2_FULL_STANDARD": 0}

    for idx, path in enumerate(md_files, start=1):
        rel = path.relative_to(KB_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        fm_m = FRONTMATTER_RE.match(text)
        fm = yaml.safe_load(fm_m.group(1)) if fm_m else {}
        body = text[fm_m.end() :] if fm_m else text

        h1_m = H1_RE.search(body)
        title = h1_m.group(1).strip() if h1_m else path.stem
        h2_list = [m.group(1).strip() for m in H2_RE.finditer(body)]
        tags = list(fm.get("retrieval_tags") or [])
        standards = list(fm.get("standards") or [])
        tier = infer_tier(rel)
        tier_counts[tier] += 1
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
        "schema_version": "2.0",
        "author": "David Oertel",
        "license": "MIT",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_documents": len(documents),
        "tier_counts": tier_counts,
        "retrieval_strategy": {
            "primary_rule": "ALWAYS query TIER_1_OPERATIVE documents first using precision_queries before escalating to TIER_2_FULL_STANDARD to prevent RAG dilution in pgvector.",
            "active_case_files_rule": "NEVER evaluate active case uploads via File Search - always use Code Interpreter (/mnt/data/case_kb_master.json).",
            "chunk_size_target": 1500,
        },
        "quick_router_by_discipline": router,
        "documents": documents,
    }

    encoded = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    OUT_KB_INDEX.write_text(encoded, encoding="utf-8")
    MIRROR_CORE_INDEX.parent.mkdir(parents=True, exist_ok=True)
    MIRROR_CORE_INDEX.write_text(encoded, encoding="utf-8")
    SHARED_INDEX.parent.mkdir(parents=True, exist_ok=True)
    SHARED_INDEX.write_text(encoded, encoding="utf-8")
    print(f"[KB Index] Built {OUT_KB_INDEX.relative_to(WORKSPACE_ROOT)} ({len(documents)} docs: {tier_counts}) & mirrored to 8d-case-core")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

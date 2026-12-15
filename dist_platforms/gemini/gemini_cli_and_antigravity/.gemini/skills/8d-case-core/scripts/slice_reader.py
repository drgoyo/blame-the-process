#!/usr/bin/env python3
"""Targeted Two-Pass Slice Reader & Atomic Coverage Ledger for `8d-case-core`.

Provides CLI and Python APIs:
- `--nav-only`: display embedded Navigation Map + remaining `unconsumed_unit_ids`
- `--lines START:END`: read exact 1-based line range from `<src_id>_clean.md`
- `--pages A-B`: read physical PDF page range `A..B`
- `--section SEC_ID`: read section by `SEC_ID` from `toc_hierarchy`
- `--sheet NAME [--rows A:B]`: read Excel/CSV sheet chunks
- `--search QUERY [--context 5]`: case-insensitive search with context lines
- `--mark-consumed`: atomically record read `unit_ids` into `<src_id>_inventory.json`
  and optional `case_kb_master.json`, recomputing `scan_coverage = len(consumed) / len(required)`.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUTHOR = "David Oertel"
LICENSE = "MIT"
__author__ = AUTHOR
__license__ = LICENSE


def _load_inventory(inventory_path: Path) -> tuple[dict[str, Any], list[str]]:
    if not inventory_path.is_file():
        raise FileNotFoundError(f"Inventory file not found: {inventory_path}")
    inv = json.loads(inventory_path.read_text(encoding="utf-8"))
    clean_p = Path(inv["clean_md_path"])
    if not clean_p.is_file():
        alt = inventory_path.parent / clean_p.name
        if alt.is_file():
            clean_p = alt
        else:
            raise FileNotFoundError(f"Clean Markdown file not found: {clean_p}")
    lines = clean_p.read_text(encoding="utf-8").splitlines()
    return inv, lines


def _extract_nav_block(lines: list[str]) -> str:
    out: list[str] = []
    in_nav = False
    for ln in lines:
        if ln.strip() == "<!-- NAV_MAP_START -->":
            in_nav = True
        if in_nav:
            out.append(ln)
        if ln.strip() == "<!-- NAV_MAP_END -->":
            break
    return "\n".join(out)


def _merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not intervals:
        return []
    ordered = sorted((int(a), int(b)) for a, b in intervals)
    merged: list[list[int]] = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def _sync_master_json(master_path: Path, inv: dict[str, Any]) -> None:
    if not master_path.is_file():
        return
    case = json.loads(master_path.read_text(encoding="utf-8"))
    src_id = inv.get("src_id")
    sha = inv.get("sha256")
    changed = False
    for entry in case.get("sources_manifest", []):
        if entry.get("src_id") == src_id or entry.get("sha256") == sha:
            entry["required_unit_ids"] = list(inv.get("required_unit_ids", []))
            entry["consumed_unit_ids"] = list(inv.get("consumed_unit_ids", []))
            entry["scan_coverage"] = float(inv.get("scan_coverage", 0.0))
            entry["ghost_pages"] = list(inv.get("ghost_pages", []))
            entry["ghost_pages_acknowledged"] = list(inv.get("ghost_pages_acknowledged", []))
            entry["ocr_required_pages"] = list(inv.get("ocr_required_pages", []))
            entry["ocr_resolved_pages"] = list(inv.get("ocr_resolved_pages", []))
            entry["pending_vision"] = bool(inv.get("pending_vision", False))
            if entry.get("status") != "PROCESSED_100PCT" and entry["scan_coverage"] > 0.0:
                entry["status"] = "PARTIAL" if entry["scan_coverage"] < 1.0 else "READ_100PCT_PENDING_VERIFY"
            changed = True
    if changed:
        case["updated_at"] = datetime.now(timezone.utc).isoformat()
        master_path.write_text(json.dumps(case, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _book_consumption(
    inv: dict[str, Any],
    inventory_path: Path,
    full_unit_ids: list[str],
    line_range: tuple[int, int] | None = None,
    master_path: str | Path | None = None,
) -> None:
    consumed_set = set(inv.get("consumed_unit_ids", []))
    required_list = list(inv.get("required_unit_ids", []))
    required_set = set(required_list)
    line_spans: dict[str, list[list[int]]] = inv.setdefault("consumed_line_spans", {})

    for uid in full_unit_ids:
        if uid in required_set:
            consumed_set.add(uid)

    if line_range is not None:
        r_start, r_end = line_range
        for u in inv.get("units", []):
            uid = u["unit_id"]
            u_start, u_end = int(u["line_start"]), int(u["line_end"])
            ov_s = max(r_start, u_start)
            ov_e = min(r_end, u_end)
            if ov_s <= ov_e:
                merged = _merge_intervals([*line_spans.get(uid, []), [ov_s, ov_e]])
                line_spans[uid] = merged
                if len(merged) == 1 and merged[0][0] <= u_start and merged[0][1] >= u_end:
                    consumed_set.add(uid)

    ordered_consumed = [uid for uid in required_list if uid in consumed_set]
    inv["consumed_unit_ids"] = ordered_consumed

    ack_ghosts = set(inv.get("ghost_pages_acknowledged", []))
    for gp in inv.get("ghost_pages", []):
        if f"pdf:page_{gp}" in consumed_set:
            ack_ghosts.add(int(gp))
    inv["ghost_pages_acknowledged"] = sorted(ack_ghosts)

    inv["scan_coverage"] = round(len(ordered_consumed) / len(required_list), 6) if required_list else 1.0
    inv["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    if inv.get("status") not in {"PROCESSED_100PCT", "PENDING_VISION"} and ordered_consumed:
        inv["status"] = "PARTIAL" if inv["scan_coverage"] < 1.0 else "READ_100PCT_PENDING_VERIFY"

    tmp_p = inventory_path.with_suffix(".json.tmp")
    tmp_p.write_text(json.dumps(inv, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    tmp_p.replace(inventory_path)

    if master_path is not None:
        _sync_master_json(Path(master_path), inv)


def read_slice(
    inventory_path: str | Path,
    *,
    nav_only: bool = False,
    lines_spec: str | None = None,
    pages_spec: str | None = None,
    section_id: str | None = None,
    sheet_name: str | None = None,
    rows_spec: str | None = None,
    search_query: str | None = None,
    context_lines: int = 5,
    mark_consumed: bool = False,
    master_path: str | Path | None = None,
) -> dict[str, Any]:
    """Read an addressed slice of `<src_id>_clean.md` and optionally record unit consumption."""
    inv_p = Path(inventory_path)
    inv, lines = _load_inventory(inv_p)
    units_by_id = {u["unit_id"]: u for u in inv.get("units", [])}

    if nav_only:
        unconsumed = [u for u in inv["required_unit_ids"] if u not in set(inv.get("consumed_unit_ids", []))]
        return {
            "src_id": inv["src_id"],
            "mode": "nav_only",
            "scan_coverage": inv["scan_coverage"],
            "required_unit_count": len(inv["required_unit_ids"]),
            "consumed_unit_ids": inv.get("consumed_unit_ids", []),
            "unconsumed_unit_ids": unconsumed,
            "ghost_pages": inv.get("ghost_pages", []),
            "ocr_required_pages": inv.get("ocr_required_pages", []),
            "navigation_map": _extract_nav_block(lines),
        }

    matched_units: list[str] = []
    rendered_chunks: list[str] = []
    line_interval: tuple[int, int] | None = None
    mode = "unknown"

    if lines_spec:
        mode = "lines"
        parts = lines_spec.replace("-", ":").split(":")
        start_l = max(1, int(parts[0]))
        end_l = min(len(lines), int(parts[1]) if len(parts) > 1 else start_l)
        if start_l > end_l:
            raise ValueError(f"Invalid line range {lines_spec}")
        line_interval = (start_l, end_l)
        rendered_chunks.append("\n".join(f"L{ln_no}: {lines[ln_no - 1]}" for ln_no in range(start_l, end_l + 1)))
        for u in inv.get("units", []):
            if start_l <= int(u["line_start"]) and end_l >= int(u["line_end"]):
                matched_units.append(u["unit_id"])

    elif pages_spec:
        mode = "pages"
        parts = pages_spec.replace(":", "-").split("-")
        p_start = int(parts[0])
        p_end = int(parts[1]) if len(parts) > 1 else p_start
        for pno in range(p_start, p_end + 1):
            uid = f"pdf:page_{pno}"
            if uid not in units_by_id:
                raise KeyError(f"Physical page unit {uid} not found in {inv['src_id']}")
            u = units_by_id[uid]
            matched_units.append(uid)
            rendered_chunks.append("\n".join(lines[u["line_start"] - 1 : u["line_end"]]))

    elif section_id:
        mode = "section"
        sec = next((s for s in inv.get("toc_hierarchy", []) if s.get("sec_id") == section_id), None)
        if sec is None:
            raise KeyError(f"Section {section_id!r} not found in toc_hierarchy")
        for uid in sec.get("unit_ids", []):
            if uid in units_by_id:
                u = units_by_id[uid]
                matched_units.append(uid)
                rendered_chunks.append("\n".join(lines[u["line_start"] - 1 : u["line_end"]]))

    elif sheet_name:
        mode = "sheet"
        r_min, r_max = 1, 10**9
        if rows_spec:
            r_parts = rows_spec.replace("-", ":").split(":")
            r_min = int(r_parts[0])
            r_max = int(r_parts[1]) if len(r_parts) > 1 else r_min

        for u in inv.get("units", []):
            if u.get("sheet_name") == sheet_name:
                u_r1 = int(u.get("row_start", 1))
                u_r2 = int(u.get("row_end", 1))
                if max(r_min, u_r1) <= min(r_max, u_r2):
                    if rows_spec is None or (r_min <= u_r1 and r_max >= u_r2):
                        matched_units.append(u["unit_id"])
                    rendered_chunks.append("\n".join(lines[u["line_start"] - 1 : u["line_end"]]))
        if not rendered_chunks:
            raise KeyError(f"No chunks matched sheet={sheet_name!r}, rows={rows_spec!r}")

    elif search_query:
        mode = "search"
        q_low = search_query.lower()
        hit_windows: list[list[int]] = []
        hit_units: list[str] = []
        for idx_0, ln in enumerate(lines):
            if q_low in ln.lower():
                ln_1 = idx_0 + 1
                w_s = max(1, ln_1 - context_lines)
                w_e = min(len(lines), ln_1 + context_lines)
                hit_windows.append([w_s, w_e])
                for u in inv.get("units", []):
                    if int(u["line_start"]) <= ln_1 <= int(u["line_end"]) and u["unit_id"] not in hit_units:
                        hit_units.append(u["unit_id"])
        for w_s, w_e in _merge_intervals(hit_windows):
            rendered_chunks.append("\n".join(f"L{n}: {lines[n - 1]}" for n in range(w_s, w_e + 1)))
            if mark_consumed:
                _book_consumption(inv, inv_p, [], line_range=(w_s, w_e), master_path=master_path)
        return {
            "src_id": inv["src_id"],
            "mode": mode,
            "query": search_query,
            "matching_unit_ids": hit_units,
            "scan_coverage": inv["scan_coverage"],
            "unconsumed_unit_ids": [u for u in inv["required_unit_ids"] if u not in set(inv.get("consumed_unit_ids", []))],
            "content": "\n---\n".join(rendered_chunks),
        }
    else:
        raise ValueError("Specify one of --nav-only, --lines, --pages, --section, --sheet, or --search")

    if mark_consumed:
        _book_consumption(inv, inv_p, matched_units, line_range=line_interval, master_path=master_path)

    unconsumed = [u for u in inv["required_unit_ids"] if u not in set(inv.get("consumed_unit_ids", []))]
    return {
        "src_id": inv["src_id"],
        "mode": mode,
        "read_unit_ids": matched_units,
        "marked_consumed": mark_consumed,
        "scan_coverage": inv["scan_coverage"],
        "consumed_unit_ids": inv.get("consumed_unit_ids", []),
        "unconsumed_unit_ids": unconsumed,
        "content": "\n\n".join(rendered_chunks),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Targeted Two-Pass Slice Reader & Atomic Coverage Ledger")
    ap.add_argument("--inventory", help="Direct path to <src_id>_inventory.json")
    ap.add_argument("--src-id", default="SRC-001", help="Source ID if --inventory is omitted")
    ap.add_argument("--intake-dir", default="/mnt/data/intake", help="Intake directory if --inventory is omitted")
    ap.add_argument("--nav-only", action="store_true", help="Return Navigation Map and open unconsumed units")
    ap.add_argument("--lines", help="1-based line slice START:END")
    ap.add_argument("--pages", help="Physical PDF page range A-B")
    ap.add_argument("--section", help="Section ID (e.g. SEC-01)")
    ap.add_argument("--sheet", help="Excel/CSV sheet name")
    ap.add_argument("--rows", help="Optional row range A:B for --sheet")
    ap.add_argument("--search", help="Case-insensitive search query")
    ap.add_argument("--context", type=int, default=5, help="Context lines around --search hits")
    ap.add_argument("--mark-consumed", action="store_true", help="Atomically mark read units as consumed")
    ap.add_argument("--master", default=None, help="Optional path to case_kb_master.json for live coverage sync")
    args = ap.parse_args()

    inv_path = Path(args.inventory) if args.inventory else (Path(args.intake_dir) / f"{args.src_id}_inventory.json")
    res = read_slice(
        inv_path,
        nav_only=args.nav_only,
        lines_spec=args.lines,
        pages_spec=args.pages,
        section_id=args.section,
        sheet_name=args.sheet,
        rows_spec=args.rows,
        search_query=args.search,
        context_lines=args.context,
        mark_consumed=args.mark_consumed,
        master_path=args.master,
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

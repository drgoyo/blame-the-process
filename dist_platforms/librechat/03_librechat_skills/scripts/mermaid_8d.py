"""Mermaid & Native Offline Matplotlib Fishbone Diagram Generators for Automotive 8D (`8d-rca-ishikawa-5why`).

Produces safe Mermaid syntax (`<= 44`-char quoted labels, zero HTML tags) and a local `matplotlib`
6M Fishbone PNG fallback (`MERMAID_RENDER_UNAVAILABLE`, zero external APIs/CDNs/npx, `< 800 KiB` auto-DPI
step-down, and collision-free `_v01_<sha8>.png` versioned filenames).

Author: drgoyo
License: MIT
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any

AUTHOR = "drgoyo"
LICENSE = "MIT"
MAX_INLINE_PNG_BYTES = 800 * 1024

SIX_M_ORDER: tuple[str, ...] = (
    "Man",
    "Machine",
    "Method",
    "Material",
    "Measurement",
    "Milieu",
)


def _q(text: str, max_len: int = 44) -> str:
    """Sanitize and clamp node labels for clean Mermaid rendering."""
    clean = " ".join(
        str(text).replace('"', "'").replace("<", "(").replace(">", ")").replace("\n", " ").split()
    )
    if len(clean) > max_len:
        clean = clean[: max_len - 3].rstrip() + "..."
    return f'"{clean}"'


def render_ishikawa_5why_hybrid(
    case_id: str,
    ishikawa_6m: dict[str, list[Any]],
    rco_chain: list[str] | None = None,
    rce_chain: list[str] | None = None,
) -> str:
    """Render an Automotive Engineering Slate styled 6M Ishikawa + RCO/RCE 5-Why hybrid flowchart."""
    lines = [
        "flowchart RL",
        f'  PROBLEM["Case {_q(case_id, 24).strip(chr(34))}"]',
        "  style PROBLEM fill:#253746,stroke:#253746,color:#FFFFFF",
    ]

    for idx, branch in enumerate(SIX_M_ORDER, start=1):
        b_id = f"M{idx}"
        lines.append(f"  {b_id}[{_q(branch)}] --> PROBLEM")
        lines.append(f"  style {b_id} fill:#59788E,stroke:#253746,color:#FFFFFF")
        causes = ishikawa_6m.get(branch) or ishikawa_6m.get(branch.lower()) or []
        if not causes:
            c_id = f"{b_id}_EMPTY"
            lines.append(f"  {c_id}[{_q('[MISSING INPUT / Verify]')}] --> {b_id}")
            lines.append(f"  style {c_id} fill:#FFF3CD,stroke:#D9A404,color:#253746")
        else:
            for c_idx, cause in enumerate(causes, start=1):
                label = cause.get("cause", cause) if isinstance(cause, dict) else str(cause)
                c_id = f"{b_id}_C{c_idx}"
                lines.append(f"  {c_id}[{_q(label)}] --> {b_id}")
                lines.append(f"  style {c_id} fill:#F4F6F8,stroke:#A0AAB2,color:#253746")

    if rco_chain:
        prev = "PROBLEM"
        for idx, step in enumerate(rco_chain, start=1):
            nid = f"RCO_W{idx}"
            lines.append(f"  {nid}[{_q(f'RCO W{idx}: {step}')}] --> {prev}")
            lines.append(f"  style {nid} fill:#F4F6F8,stroke:#253746,color:#253746")
            prev = nid

    if rce_chain:
        prev = "PROBLEM"
        for idx, step in enumerate(rce_chain, start=1):
            nid = f"RCE_W{idx}"
            lines.append(f"  {nid}[{_q(f'RCE W{idx}: {step}')}] --> {prev}")
            lines.append(f"  style {nid} fill:#F4F6F8,stroke:#59788E,color:#253746")
            prev = nid

    return "\n".join(lines) + "\n"


def render_fta(top_event: str, branches: list[dict[str, Any]]) -> str:
    """Render a top-down Fault Tree Analysis (FTA) Mermaid diagram."""
    lines = [
        "flowchart TD",
        f"  TOP[{_q(top_event)}]",
        "  style TOP fill:#253746,stroke:#253746,color:#FFFFFF",
    ]
    for b_idx, branch in enumerate(branches, start=1):
        gate_type = str(branch.get("gate") or branch.get("type") or "OR").upper()
        gate_id = re.sub(r"[^A-Za-z0-9_]", "_", str(branch.get("id", f"GATE_{b_idx}")))
        gate_label = str(branch.get("label", gate_type))
        lines.append(f"  TOP --> {gate_id}[{_q(f'{gate_type}: {gate_label}')}]")
        lines.append(f"  style {gate_id} fill:#59788E,stroke:#253746,color:#FFFFFF")
        for e_idx, evt in enumerate(branch.get("events", []), start=1):
            e_id = f"{gate_id}_E{e_idx}"
            lines.append(f"  {gate_id} --> {e_id}[{_q(str(evt))}]")
            lines.append(f"  style {e_id} fill:#F4F6F8,stroke:#A0AAB2,color:#253746")
    return "\n".join(lines) + "\n"


def render_native_matplotlib_fishbone_png(
    problem_statement: str,
    six_m: dict[str, list[Any]],
    output_png_path: str | Path,
    *,
    case_id: str = "CASE",
    dpi: int = 150,
) -> dict[str, Any]:
    """Render an offline native `matplotlib` 6M Fishbone PNG (`< 800 KiB`, 0 external APIs/CDNs/npx)."""
    import matplotlib

    matplotlib.use("Agg", force=False)
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    out_p = Path(output_png_path)
    safe_cid = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(case_id)) or "CASE"
    if out_p.is_dir() or (not out_p.suffix):
        out_p.mkdir(parents=True, exist_ok=True)
        max_seq = 0
        for existing_p in out_p.glob(f"{safe_cid}_fishbone_6m_v*_*.png"):
            stem_tail = existing_p.stem[len(f"{safe_cid}_fishbone_6m_v") :]
            seq_part = stem_tail.split("_", 1)[0]
            if seq_part.isdigit():
                max_seq = max(max_seq, int(seq_part))
        next_seq = max_seq + 1
        sha8_seed = hashlib.sha256(f"{safe_cid}:{problem_statement}:{next_seq}".encode("utf-8")).hexdigest()[:8]
        out_p = out_p / f"{safe_cid}_fishbone_6m_v{next_seq:02d}_{sha8_seed}.png"
    else:
        out_p.parent.mkdir(parents=True, exist_ok=True)

    fig = Figure(figsize=(11.5, 6.2), dpi=dpi, facecolor="#FFFFFF")
    FigureCanvasAgg(fig)
    ax = fig.subplots(1, 1)
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(-3.4, 3.6)
    ax.axis("off")

    ax.annotate(
        "",
        xy=(9.3, 0.0),
        xytext=(0.7, 0.0),
        arrowprops={"arrowstyle": "->", "lw": 2.4, "color": "#253746"},
    )
    prob_txt = str(problem_statement or "[MISSING INPUT]")[:56]
    ax.text(
        10.55,
        0.0,
        f"Problem:\n{prob_txt}",
        ha="center",
        va="center",
        fontsize=9.5,
        fontweight="bold",
        color="#FFFFFF",
        bbox={"boxstyle": "round,pad=0.5", "facecolor": "#253746", "edgecolor": "#1A252F"},
    )

    rib_specs = [
        ("Man", 2.4, 2.5, 1.0),
        ("Machine", 5.2, 2.5, 1.0),
        ("Material", 8.0, 2.5, 1.0),
        ("Method", 2.4, -2.5, -1.0),
        ("Measurement", 5.2, -2.5, -1.0),
        ("Milieu", 8.0, -2.5, -1.0),
    ]
    for label, x_root, y_tip, sign in rib_specs:
        x_tip = x_root - 1.15
        ax.plot([x_tip, x_root], [y_tip, 0.0], color="#59788E", lw=1.9)
        ax.text(
            x_tip,
            y_tip + (0.25 * sign),
            label,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#253746",
            bbox={"boxstyle": "round,pad=0.28", "facecolor": "#E9EEF2", "edgecolor": "#59788E"},
        )
        raw_causes = six_m.get(label) or six_m.get(label.lower()) or ["[MISSING INPUT / Verify]"]
        for idx, c_item in enumerate(raw_causes[:3]):
            c_val = c_item.get("cause", c_item) if isinstance(c_item, dict) else c_item
            frac = 0.28 + 0.24 * idx
            cx = x_root - 1.15 * (1.0 - frac)
            cy = y_tip * (1.0 - frac)
            c_txt = str(c_val)[:36]
            ax.plot([cx - 0.85, cx], [cy, cy], color="#A0AAB2", lw=1.2)
            ax.text(cx - 0.9, cy, c_txt, ha="right", va="center", fontsize=8.0, color="#1A252F")

    ax.text(
        0.5,
        3.35,
        "Ishikawa 6M — Native Local Visualization (matplotlib fallback | MERMAID_RENDER_UNAVAILABLE)",
        ha="left",
        va="center",
        fontsize=8.5,
        style="italic",
        color="#5C6B77",
    )

    tmp_p = out_p.with_name(f".{out_p.name}.tmp.{os.getpid()}.png")
    candidate_dpis = [int(dpi)] + [d for d in (120, 96, 72, 60) if d < int(dpi)]
    used_dpi = int(dpi)
    for try_dpi in candidate_dpis:
        used_dpi = try_dpi
        fig.savefig(str(tmp_p), dpi=try_dpi, bbox_inches="tight", facecolor="#FFFFFF")
        if tmp_p.stat().st_size < MAX_INLINE_PNG_BYTES:
            break
    os.replace(tmp_p, out_p)

    raw_bytes = out_p.read_bytes()
    return {
        "png_path": str(out_p),
        "size_bytes": len(raw_bytes),
        "dpi_used": used_dpi,
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "visualization_type": "NATIVE_MATPLOTLIB_FISHBONE_FALLBACK",
    }


def render_fishbone_with_local_fallback(
    problem_statement: str,
    six_m: dict[str, list[Any]],
    rco_chain: list[str] | None = None,
    rce_chain: list[str] | None = None,
    *,
    output_png_path: str | Path | None = None,
    case_id: str = "CASE",
    mermaid_cli_available: bool = False,
) -> dict[str, Any]:
    """Return Mermaid source + offline fallback PNG without ever calling external APIs/CDNs/npx."""
    mmd_src = render_ishikawa_5why_hybrid(case_id, six_m, rco_chain, rce_chain)
    render_status = "MERMAID_CLI_AVAILABLE" if mermaid_cli_available else "MERMAID_RENDER_UNAVAILABLE"
    fallback_png = None
    if not mermaid_cli_available and output_png_path is not None:
        fallback_png = render_native_matplotlib_fishbone_png(
            problem_statement, six_m, output_png_path, case_id=case_id
        )
    return {
        "render_status": render_status,
        "external_network_used": False,
        "mermaid_source": mmd_src,
        "fallback_png": fallback_png,
    }

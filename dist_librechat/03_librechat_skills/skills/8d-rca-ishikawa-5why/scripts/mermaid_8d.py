"""Mermaid diagram generator for 6M Ishikawa + 5-Why Hybrid and Fault Tree Analysis (FTA).

Author: David Oertel
License: MIT
"""

from __future__ import annotations

from typing import Any

AUTHOR = "David Oertel"
LICENSE = "MIT"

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
    clean = " ".join(str(text).replace('"', "'").replace("\n", " ").split())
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
        causes = ishikawa_6m.get(branch, [])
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
        gate_type = str(branch.get("gate", "OR")).upper()
        gate_id = f"GATE_{b_idx}"
        gate_label = str(branch.get("label", gate_type))
        lines.append(f"  TOP --> {gate_id}[{_q(f'{gate_type}: {gate_label}')}]")
        lines.append(f"  style {gate_id} fill:#59788E,stroke:#253746,color:#FFFFFF")
        for e_idx, evt in enumerate(branch.get("events", []), start=1):
            e_id = f"{gate_id}_E{e_idx}"
            lines.append(f"  {gate_id} --> {e_id}[{_q(str(evt))}]")
            lines.append(f"  style {e_id} fill:#F4F6F8,stroke:#A0AAB2,color:#253746")
    return "\n".join(lines) + "\n"

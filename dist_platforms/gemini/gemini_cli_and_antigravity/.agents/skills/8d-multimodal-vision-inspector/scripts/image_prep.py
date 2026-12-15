"""Lossless image preparation and quadrant cropping for high-resolution engineering artifacts.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import fitz
from PIL import Image

AUTHOR = "David Oertel"
LICENSE = "MIT"


def generate_lossless_quadrant_crops(
    image_path: Path | str,
    out_dir: Path | str,
    overlap_ratio: float = 0.08,
) -> list[dict[str, Any]]:
    """Create lossless 2x2 quadrant crops without altering or regenerating the source image."""
    src = Path(image_path)
    if not src.exists():
        raise FileNotFoundError(f"Source image does not exist: {src}")

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    crops: list[dict[str, Any]] = []
    with Image.open(src) as img:
        w, h = img.size
        ox = int(w * overlap_ratio)
        oy = int(h * overlap_ratio)
        mx = w // 2
        my = h // 2

        boxes = {
            "top_left": (0, 0, min(w, mx + ox), min(h, my + oy)),
            "top_right": (max(0, mx - ox), 0, w, min(h, my + oy)),
            "bottom_left": (0, max(0, my - oy), min(w, mx + ox), h),
            "bottom_right": (max(0, mx - ox), max(0, my - oy), w, h),
        }

        for name, box in boxes.items():
            crop_img = img.crop(box)
            out_file = out_root / f"{src.stem}__{name}.png"
            crop_img.save(out_file, format="PNG")
            crops.append(
                {
                    "quadrant": name,
                    "path": str(out_file),
                    "width": crop_img.width,
                    "height": crop_img.height,
                    "box": list(box),
                }
            )
    return crops


def render_pdf_page_and_crop(
    pdf_path: Path | str,
    page_index: int,
    out_dir: Path | str,
    dpi: int = 200,
) -> dict[str, Any]:
    """Render a technical drawing PDF page at high DPI and generate 2x2 lossless crops."""
    src = Path(pdf_path)
    if not src.exists():
        raise FileNotFoundError(f"PDF does not exist: {src}")

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(src)
    try:
        if page_index < 0 or page_index >= len(doc):
            raise IndexError(f"Page index {page_index} out of range (pages={len(doc)})")
        page = doc[page_index]
        pix = page.get_pixmap(dpi=dpi)
        full_png = out_root / f"{src.stem}_p{page_index + 1}_full.png"
        pix.save(str(full_png))
    finally:
        doc.close()

    quadrants = generate_lossless_quadrant_crops(full_png, out_root)
    return {
        "source_pdf": str(src),
        "page": page_index + 1,
        "full_png": str(full_png),
        "quadrants": quadrants,
    }

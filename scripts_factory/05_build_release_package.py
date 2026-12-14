#!/usr/bin/env python3
"""Build SHA256_MANIFEST.json and production LibreChat Release ZIP v1.0.0.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

AUTHOR = "David Oertel"
LICENSE = "MIT"
RELEASE_NAME = "Blame_the_Process_LibreChat_Release_v1.0.0.zip"

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_ROOT = REPO_ROOT / "dist_librechat"
RELEASES_DIR = REPO_ROOT / "releases"

SKIP_PARTS = frozenset({"__pycache__", ".pytest_cache", ".venv", ".git"})


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _iter_release_files() -> list[tuple[Path, Path]]:
    items: list[tuple[Path, Path]] = []
    for root_name in ("README.md", "LICENSE", "THIRD_PARTY_NOTICES.md"):
        p = REPO_ROOT / root_name
        if not p.is_file():
            raise FileNotFoundError(f"Required release file missing: {p}")
        items.append((p, Path(root_name)))

    manifest_path = DIST_ROOT / "SHA256_MANIFEST.json"
    for p in sorted(DIST_ROOT.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        if p.resolve() == manifest_path.resolve():
            continue
        items.append((p, p.relative_to(REPO_ROOT)))
    return items


def build_release() -> dict[str, str | int]:
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    files = _iter_release_files()

    manifest_entries = [
        {
            "path": rel.as_posix(),
            "size_bytes": src.stat().st_size,
            "sha256": _sha256(src),
        }
        for src, rel in files
    ]

    manifest = {
        "schema_version": "1.0",
        "release_tag": "v1.0.0",
        "author": AUTHOR,
        "license": LICENSE,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(manifest_entries),
        "files": manifest_entries,
    }
    manifest_path = DIST_ROOT / "SHA256_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    # Add SHA256_MANIFEST.json to release ZIP
    zip_files = files + [(manifest_path, manifest_path.relative_to(REPO_ROOT))]
    zip_path = RELEASES_DIR / RELEASE_NAME
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src, rel in zip_files:
            zf.write(src, arcname=rel.as_posix())

    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt ZIP CRC detected in release archive: {bad}")

    zip_sha = _sha256(zip_path)
    sha_path = RELEASES_DIR / f"{RELEASE_NAME}.sha256"
    sha_path.write_text(f"{zip_sha}  {RELEASE_NAME}\n", encoding="utf-8")

    return {
        "release_zip": str(zip_path),
        "sha256": zip_sha,
        "manifest_files": len(manifest_entries),
        "zip_members": len(zip_files),
    }


if __name__ == "__main__":
    info = build_release()
    print(json.dumps(info, indent=2))

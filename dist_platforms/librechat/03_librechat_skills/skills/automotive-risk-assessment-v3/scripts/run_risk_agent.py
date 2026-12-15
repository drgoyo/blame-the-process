#!/usr/bin/env python3
"""Deterministic CLI runner for Automotive Risk Assessment v3.1.

Author: David Oertel
License: MIT
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from risk_excel_generator_v3_1 import evaluate_and_export, reexport_existing_xlsx  # noqa: E402

AUTHOR = "David Oertel"
LICENSE = "MIT"


def main() -> int:
    parser = argparse.ArgumentParser(description="Automotive Risk Assessment v3.1 Runner")
    parser.add_argument("--input", help="Path to Risk Assessment JSON payload (schema v2.0)")
    parser.add_argument("--output-dir", default=".", help="Output directory for generated .xlsx")
    parser.add_argument("--template", default=None, help="Optional explicit path to Automotive_Risk_Assessment_Template_EN.xlsx")
    parser.add_argument("--reexport-xlsx", default=None, help="Re-export and verify an existing .xlsx workbook")
    parser.add_argument("--reexport-output", default=None, help="Output path for --reexport-xlsx")
    args = parser.parse_args()

    if args.reexport_xlsx:
        if not args.reexport_output:
            raise SystemExit("--reexport-output is required when using --reexport-xlsx")
        res = reexport_existing_xlsx(args.reexport_xlsx, args.reexport_output)
        print(json.dumps(res, indent=2))
        return 0

    if not args.input:
        raise SystemExit("Provide either --input <payload.json> or --reexport-xlsx <file.xlsx>")

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    case_id = str(payload["case"]["id"]).replace("/", "_")
    out_path = Path(args.output_dir) / f"Risk_Assessment_{case_id}_v3_1.xlsx"
    res = evaluate_and_export(payload, out_path, template_path=args.template)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

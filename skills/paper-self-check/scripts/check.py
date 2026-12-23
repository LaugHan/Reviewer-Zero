#!/usr/bin/env python3
"""Unified English CLI wrapper forwarding to institutional Reviewer-Zero skill checkers."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys


SKILLS_DIR = Path(__file__).resolve().parents[2]
SCAN_SCRIPT = Path(__file__).resolve().parent / "scan.py"


def forward(script: Path, args: list[str]) -> int:
    proc = subprocess.run([sys.executable, "-B", str(script), *args])
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reviewer-Zero convenience CLI (forwards to standalone institutional skill scripts)."
    )
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan", help="Run all applicable offline institutional checks on a file or directory")
    sub.add_parser("compare", help="[eth-sri] Keyed baseline/version CSV comparison")
    sub.add_parser("offset", help="[data-colada] Consecutive constant-difference runs between two CSV columns")
    sub.add_parser("mean", help="[eth-sri] Recompute equal-weight averages from run columns")
    sub.add_parser("grim", help="[scrutiny-grim] Exact GRIM granularity test")
    sub.add_parser("image", help="[bik-ori] Exact 8-orientation pixel match between two images")

    known, rest = parser.parse_known_args(argv)
    prefix = ["--json"] if known.json else []
    cmd = known.cmd
    if cmd == "scan":
        return forward(SCAN_SCRIPT, [*prefix, *rest])
    if cmd == "compare":
        return forward(SKILLS_DIR / "eth-sri" / "scripts" / "check.py", [*prefix, "baseline-diff", *rest])
    if cmd == "offset":
        return forward(SKILLS_DIR / "data-colada" / "scripts" / "check.py", [*prefix, "offset-runs", *rest])
    if cmd == "mean":
        return forward(SKILLS_DIR / "eth-sri" / "scripts" / "check.py", [*prefix, "table-mean", *rest])
    if cmd == "grim":
        return forward(SKILLS_DIR / "scrutiny-grim" / "scripts" / "check.py", [*prefix, "grim", *rest])
    if cmd == "image":
        return forward(SKILLS_DIR / "bik-ori" / "scripts" / "check.py", [*prefix, "exact-dups", *rest])
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

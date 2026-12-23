#!/usr/bin/env python3
"""Unified offline Reviewer-Zero scanner orchestrating institutional Skill checkers.

Python 3.9+. Runs read-only, offline by default (--online opt-in for Crossref DOIs only).
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys


SKILLS_DIR = Path(__file__).resolve().parents[2]

TEXT_EXTS = {".txt", ".md", ".tex", ".pdf"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def run_checker(skill: str, subargs: list[str]) -> dict:
    script = SKILLS_DIR / skill / "scripts" / "check.py"
    proc = subprocess.run(
        [sys.executable, "-B", str(script), "--json", *subargs],
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        return {"error": proc.stderr.strip() or f"exit code {proc.returncode}", "flagged": 0}
    return json.loads(proc.stdout)


def discover_files(target: Path) -> dict[str, list[Path]]:
    inv: dict[str, list[Path]] = {"pdf": [], "text": [], "bib": [], "csv": [], "xlsx": [], "images": []}
    candidates = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file())
    for p in candidates:
        if any(part.startswith(".") for part in p.parts):
            continue
        ext = p.suffix.lower()
        if ext == ".pdf":
            inv["pdf"].append(p)
        elif ext in {".txt", ".md", ".tex"}:
            inv["text"].append(p)
        elif ext == ".bib":
            inv["bib"].append(p)
        elif ext == ".csv":
            inv["csv"].append(p)
        elif ext == ".xlsx":
            inv["xlsx"].append(p)
        elif ext in IMAGE_EXTS:
            inv["images"].append(p)
    return inv


def csv_numeric_headers(path: Path) -> list[str]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader, [])
            rows = [r for _, r in zip(range(5), reader) if r and len(r) == len(header)]
    except (OSError, csv.Error):
        return []
    numeric_cols = []
    for idx, name in enumerate(header):
        vals = [r[idx].strip() for r in rows if r[idx].strip()]
        if not vals:
            continue
        try:
            for v in vals:
                float(v)
            numeric_cols.append(name)
        except ValueError:
            continue
    return numeric_cols


def scan_target(target: Path, online: bool = False) -> dict:
    if not target.exists():
        raise ValueError(f"path not found: {target}")
    inv = discover_files(target)
    coverage: list[dict] = []
    details: list[dict] = []

    def record(institution: str, skill: str, check: str, status: str, flagged: int, note: str, payload: dict | None = None):
        coverage.append({
            "institution": institution,
            "skill": skill,
            "check": check,
            "status": status,
            "flagged": flagged,
            "note": note,
        })
        if payload and payload.get("flagged", 0) > 0:
            details.append(payload)

    doc_files = inv["pdf"] + inv["text"]

    # 1. ETH Zurich SRI Lab (CSV PRNG & curve-scale checks)
    if inv["csv"]:
        sri_prng_flags = 0
        sri_scale_flags = 0
        for cf in inv["csv"]:
            res = run_checker("eth-sri", ["prng-scan", str(cf)])
            if "error" not in res:
                sri_prng_flags += res.get("flagged", 0)
                if res.get("flagged", 0) > 0:
                    details.append(res)
            res2 = run_checker("eth-sri", ["curve-scale", str(cf)])
            if "error" not in res2:
                sri_scale_flags += res2.get("flagged", 0)
                if res2.get("flagged", 0) > 0:
                    details.append(res2)
        record("ETH Zurich SRI Lab", "eth-sri", "prng-scan", "flagged" if sri_prng_flags else "checked",
               sri_prng_flags, f"scanned {len(inv['csv'])} CSV file(s)")
        record("ETH Zurich SRI Lab", "eth-sri", "curve-scale", "flagged" if sri_scale_flags else "checked",
               sri_scale_flags, f"scanned {len(inv['csv'])} CSV file(s)")
    else:
        record("ETH Zurich SRI Lab", "eth-sri", "prng-scan / curve-scale", "skipped", 0,
               "no CSV curve tables found (for PDF vector plots, run eth-sri prng-scan --pdf --page N)")

    # 2. Data Colada (XLSX audit + adjacent CSV column constant-offset scan)
    if inv["xlsx"]:
        xlsx_flags = 0
        for xf in inv["xlsx"]:
            res = run_checker("data-colada", ["xlsx-audit", str(xf)])
            if "error" not in res:
                xlsx_flags += res.get("flagged", 0)
                if res.get("flagged", 0) > 0:
                    details.append(res)
        record("Data Colada", "data-colada", "xlsx-audit", "flagged" if xlsx_flags else "checked",
               xlsx_flags, f"audited {len(inv['xlsx'])} XLSX workbook(s)")
    else:
        record("Data Colada", "data-colada", "xlsx-audit", "skipped", 0, "no .xlsx files found")

    if inv["csv"]:
        off_flags = 0
        pairs_scanned = 0
        for cf in inv["csv"]:
            ncols = csv_numeric_headers(cf)
            for i in range(len(ncols) - 1):
                pairs_scanned += 1
                res = run_checker("data-colada", ["offset-runs", str(cf), ncols[i], ncols[i + 1], "--min-run", "4"])
                if "error" not in res:
                    off_flags += res.get("flagged", 0)
                    if res.get("flagged", 0) > 0:
                        details.append(res)
        status = "skipped" if pairs_scanned == 0 else ("flagged" if off_flags else "checked")
        record("Data Colada", "data-colada", "offset-runs", status, off_flags,
               f"checked {pairs_scanned} adjacent numeric column pair(s) (min_run=4)")
    else:
        record("Data Colada", "data-colada", "offset-runs", "skipped", 0, "no .csv files found")

    # 3. statcheck (APA statistical reporting scan on docs/PDFs)
    if doc_files:
        sc_flags = 0
        sc_detected = 0
        sc_errors = []
        for df in doc_files:
            res = run_checker("statcheck", ["scan", str(df)])
            if "error" in res:
                sc_errors.append(f"{df.name}: {res['error']}")
            else:
                sc_detected += res.get("tests_detected", 0)
                sc_flags += res.get("flagged", 0)
                if res.get("flagged", 0) > 0:
                    details.append(res)
        note = f"scanned {len(doc_files)} doc(s), detected {sc_detected} APA test(s)"
        if sc_errors:
            note += f" (errors: {'; '.join(sc_errors)})"
        record("statcheck (Nuijten & Epskamp)", "statcheck", "scan",
               "flagged" if sc_flags else "checked", sc_flags, note)
    else:
        record("statcheck (Nuijten & Epskamp)", "statcheck", "scan", "skipped", 0, "no PDF/text/LaTeX files found")

    # 4. Elisabeth Bik / ORI (exact & perceptual near-duplicate image scan)
    if len(inv["images"]) >= 2:
        img_args = [str(p) for p in inv["images"]]
        ex = run_checker("bik-ori", ["exact-dups", *img_args])
        nd = run_checker("bik-ori", ["near-dups", *img_args])
        if "error" in ex:
            record("Elisabeth Bik / ORI / EMBO", "bik-ori", "exact-dups / near-dups", "skipped", 0, ex["error"])
        else:
            record("Elisabeth Bik / ORI / EMBO", "bik-ori", "exact-dups",
                   "flagged" if ex["flagged"] else "checked", ex["flagged"],
                   f"compared {len(inv['images'])} image(s)", ex)
            if "error" not in nd:
                record("Elisabeth Bik / ORI / EMBO", "bik-ori", "near-dups",
                       "flagged" if nd["flagged"] else "checked", nd["flagged"],
                       f"dHash screened {len(inv['images'])} image(s)", nd)
    else:
        record("Elisabeth Bik / ORI / EMBO", "bik-ori", "exact-dups / near-dups", "skipped", 0,
               "need >= 2 image files for pairwise panel screening")

    # 5. Problematic Paper Screener & Crossref
    if doc_files:
        tp_flags = 0
        ra_flags = 0
        for df in doc_files:
            tp = run_checker("pps-crossref", ["tortured-phrases", str(df)])
            if "error" not in tp:
                tp_flags += tp.get("flagged", 0)
                if tp.get("flagged", 0) > 0:
                    details.append(tp)
            ra = run_checker("pps-crossref", ["ref-audit", str(df)])
            if "error" not in ra:
                ra_flags += ra.get("flagged", 0)
                if ra.get("flagged", 0) > 0:
                    details.append(ra)
        record("Problematic Paper Screener (PPS)", "pps-crossref", "tortured-phrases",
               "flagged" if tp_flags else "checked", tp_flags, f"scanned {len(doc_files)} doc(s)")
        record("Open Science Figure-Table Audit", "pps-crossref", "ref-audit",
               "flagged" if ra_flags else "checked", ra_flags, f"audited {len(doc_files)} doc(s)")
    else:
        record("Problematic Paper Screener (PPS)", "pps-crossref", "tortured-phrases / ref-audit", "skipped", 0,
               "no PDF/text/LaTeX files found")

    doi_sources = inv["bib"] + doc_files
    if online and doi_sources:
        doi_flags = 0
        for sf in doi_sources:
            res = run_checker("pps-crossref", ["doi-check", str(sf), "--online"])
            if "error" not in res:
                doi_flags += res.get("flagged", 0)
                if res.get("flagged", 0) > 0:
                    details.append(res)
        record("Crossref / Retraction Watch", "pps-crossref", "doi-check",
               "flagged" if doi_flags else "checked", doi_flags, f"queried public DOIs from {len(doi_sources)} file(s)")
    else:
        reason = "offline by default (pass --online to query Crossref with public DOIs)" if doi_sources else "no .bib/doc files found"
        record("Crossref / Retraction Watch", "pps-crossref", "doi-check", "skipped", 0, reason)

    # 6. Explicit coverage notes for semantic/parameterized institutional skills
    record("scrutiny (GRIM / GRIMMER / DEBIT)", "scrutiny-grim", "grim / grimmer / debit", "manual_args", 0,
           "run directly with reported (n, mean, sd) values or n/mean CSV columns")
    record("BMJ / Cochrane INSPECT-SR", "inspect-sr", "flow / constraints / governance", "manual_args", 0,
           "run flow-check / constraint-check / runs-test with study protocol rules")

    return {
        "target": target.name,
        "online": online,
        "inventory": {k: len(v) for k, v in inv.items()},
        "coverage": coverage,
        "total_flagged": sum(c["flagged"] for c in coverage),
        "details": details,
    }


def format_markdown(report: dict) -> str:
    inv = report["inventory"]
    lines = [
        f"# Reviewer-Zero Pre-Check Report · `{report['target']}`",
        "",
        f"- **Mode**: {'online (Crossref DOIs enabled)' if report['online'] else 'offline (local read-only)'}",
        f"- **Files discovered**: PDF={inv['pdf']}, Text/LaTeX={inv['text']}, BibTeX={inv['bib']}, "
        f"CSV={inv['csv']}, XLSX={inv['xlsx']}, Images={inv['images']}",
        f"- **Total flagged observations**: {report['total_flagged']}",
        "",
        "## Institutional Method Coverage",
        "",
        "| Institution | Skill Pack | Check | Status | Flags | Notes |",
        "|---|---|---|---|---:|---|",
    ]
    for c in report["coverage"]:
        lines.append(
            f"| {c['institution']} | `{c['skill']}` | `{c['check']}` | {c['status']} | {c['flagged']} | {c['note']} |"
        )
    if report["details"]:
        lines.extend(["", "## Flagged Observations for Author Review", ""])
        for d in report["details"]:
            ctx = d.get("file", "images")
            if d.get("left") and d.get("right"):
                ctx = f"{ctx}: {d['left']} - {d['right']}"
            lines.append(f"### {d['institution']} · `{d['check']}` ({ctx})")
            for f in d.get("findings", []):
                lines.append(f"- **Observation**: `{json.dumps(f, ensure_ascii=False)}`")
            if d.get("benign_explanations"):
                lines.append(f"- **Benign explanations**: {' '.join(d['benign_explanations'])}")
            if d.get("next_step"):
                lines.append(f"- **Next step**: {d['next_step']}")
            lines.append("")
    else:
        lines.extend([
            "",
            "No automated discrepancies were flagged by the checks that ran. "
            "Review any `skipped` or `manual_args` rows above before concluding coverage is complete.",
        ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run applicable institutional Reviewer-Zero checks across a paper directory or file (offline by default)."
    )
    parser.add_argument("target", type=Path, help="File or directory containing manuscript, tables, and/or figure panels")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON report")
    parser.add_argument("--online", action="store_true", help="Allow querying Crossref REST API with extracted public DOIs")
    args = parser.parse_args(argv)
    try:
        report = scan_target(args.target, online=args.online)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

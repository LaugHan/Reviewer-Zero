#!/usr/bin/env python3
"""Unified offline Reviewer-Zero scanner orchestrating institutional Skill checkers.

Python 3.9+. Runs read-only, offline by default (--online opt-in for Crossref DOIs only).
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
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
    if target.is_file():
        candidates = [target]
    else:
        candidates = []
        for p in sorted(target.rglob("*")):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(target).parts
            if any(part.startswith(".") for part in rel_parts):
                continue
            candidates.append(p)
    for p in candidates:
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

    def record(institution: str, skill: str, check: str, status: str, flagged: int, note: str, payload: dict | None = None, mode: str = "Auto Script"):
        coverage.append({
            "institution": institution,
            "skill": skill,
            "check": check,
            "mode": mode,
            "status": status,
            "flagged": flagged,
            "note": note,
        })
        if payload and payload.get("flagged", 0) > 0:
            details.append(payload)

    doc_files = inv["pdf"] + inv["text"]

    # 1. ETH Zurich SRI Lab (PDF vector PRNG scan + CSV PRNG & curve-scale checks)
    if inv["pdf"]:
        pdf_prng_flags = 0
        pdf_bundles = 0
        pdf_errors = []
        for pf in inv["pdf"]:
            res = run_checker("eth-sri", ["prng-pdf", str(pf)])
            if "error" in res:
                pdf_errors.append(f"{pf.name}: {res['error']}")
            else:
                pdf_bundles += res.get("bundles_checked", 0)
                pdf_prng_flags += res.get("flagged", 0)
                if res.get("flagged", 0) > 0:
                    details.append(res)
        note = f"scanned {len(inv['pdf'])} PDF(s), {pdf_bundles} vector curve bundle(s)"
        if pdf_errors:
            note += f" (errors: {'; '.join(pdf_errors)})"
        record("ETH Zurich SRI Lab", "eth-sri", "prng-pdf",
               "flagged" if pdf_prng_flags else "checked", pdf_prng_flags, note)
    else:
        record("ETH Zurich SRI Lab", "eth-sri", "prng-pdf", "skipped", 0, "no PDF files found")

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
               "no CSV curve tables found")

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
               "flagged" if doi_flags else "checked", doi_flags, f"queried public DOIs from {len(doi_sources)} file(s)",
               mode="Opt-In Online")
    else:
        reason = "offline by default (pass --online to query Crossref with public DOIs)" if doi_sources else "no .bib/doc files found"
        record("Crossref / Retraction Watch", "pps-crossref", "doi-check", "skipped", 0, reason, mode="Opt-In Online")

    # 6. Explicit coverage notes for semantic/parameterized institutional skills
    record("scrutiny (GRIM / GRIMMER / DEBIT)", "scrutiny-grim", "grim / grimmer / debit", "manual_args", 0,
           "run directly with reported (n, mean, sd) values or n/mean CSV columns", mode="Manual Args")
    record("BMJ / Cochrane INSPECT-SR", "inspect-sr", "flow / constraints / governance", "manual_args", 0,
           "run flow-check / constraint-check / runs-test with study protocol rules", mode="Manual Args")

    return {
        "target": target.name,
        "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "online": online,
        "inventory": {k: len(v) for k, v in inv.items()},
        "coverage": coverage,
        "checks_run": sum(1 for c in coverage if c["status"] in ("checked", "flagged")),
        "checks_skipped": sum(1 for c in coverage if c["status"] in ("skipped", "manual_args")),
        "total_flagged": sum(c["flagged"] for c in coverage),
        "details": details,
    }


def format_markdown(report: dict) -> str:
    inv = report["inventory"]
    missing = []
    if inv["pdf"] == 0 and inv["text"] == 0:
        missing.append("manuscript text/PDF")
    if inv["csv"] == 0 and inv["xlsx"] == 0:
        missing.append("source data tables (CSV/XLSX)")
    if inv["images"] < 2:
        missing.append("multi-panel figure images")
    missing_str = ", ".join(missing) if missing else "None noted (verify raw logs & uncropped originals manually)"

    lines = [
        f"# Reviewer-Zero Audit Report · `{report['target']}`",
        "",
        "## 1. Audit Metadata",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| **Target** | `{report['target']}` |",
        "| **Audit Purpose** | `Automated Pre-Check` |",
        f"| **Date (UTC)** | `{report['date_utc']}` |",
        f"| **Execution Mode** | `{'Online (Crossref public DOIs only)' if report['online'] else 'Offline (local read-only)'}` |",
        f"| **Files Inventoried** | `PDF={inv['pdf']}, Text/LaTeX={inv['text']}, BibTeX={inv['bib']}, CSV={inv['csv']}, XLSX={inv['xlsx']}, Images={inv['images']}` |",
        f"| **Missing Raw Materials** | `{missing_str}` |",
        "",
        "## 2. Executive Summary",
        "",
        f"- **Automated institutional checks run**: `{report['checks_run']}`",
        f"- **Items flagged for verification**: `{report['total_flagged']}`",
        f"- **Checks skipped (missing input / manual parameters)**: `{report['checks_skipped']}`",
        "",
        "> **Neutrality Notice**: Automated flags identify observable numerical, structural, or visual discrepancies only. "
        "They do **not** prove error, fabrication, or author intent; every flagged item must be verified against raw records and benign explanations below.",
        "",
        "## 3. Institutional Method Coverage",
        "",
        "| Institution | Skill Pack | Check | Mode | Status | Flags | Notes |",
        "|---|---|---|---|---|---:|---|",
    ]
    for c in report["coverage"]:
        lines.append(
            f"| {c['institution']} | `{c['skill']}` | `{c['check']}` | {c['mode']} | `{c['status']}` | {c['flagged']} | {c['note']} |"
        )

    lines.extend(["", "## 4. Flagged Observations for Verification", ""])
    if report["details"]:
        idx = 0
        for d in report["details"]:
            ctx = d.get("file", "images")
            if d.get("left") and d.get("right"):
                ctx = f"{ctx} ({d['left']} - {d['right']})"
            benign = " ".join(d.get("benign_explanations", [])) or "See institutional sources.md for false-positive boundaries."
            next_step = d.get("next_step", "Verify against original raw records.")
            for f in d.get("findings", []):
                idx += 1
                lines.extend([
                    f"### [F-{idx:02d}] {d['institution']} · `{d['check']}`",
                    "",
                    f"- **Location**: `{ctx}`",
                    f"- **Observation & Recomputed Evidence**: `{json.dumps(f, ensure_ascii=False)}`",
                    f"- **Common Benign Explanations**: {benign}",
                    f"- **Recommended Verification / Fix**: {next_step}",
                    "",
                ])
    else:
        lines.extend([
            "No automated discrepancies were flagged by the checks that ran; review skipped and manual items in Section 3 before concluding coverage is complete.",
            "",
        ])

    lines.extend([
        "## 5. Agent & Manual Verification Notes",
        "",
        "| Check Area | Linked Skill | Status | Notes |",
        "|---|---|---|---|",
        "| Abstract claims vs. figures/tables | `pps-crossref` / `eth-sri` | `Not Assessed` | Run via coding agent following `AGENTS.md` |",
        "| Train/test isolation & baseline fairness | `inspect-sr` / `eth-sri` | `Not Assessed` | Run via coding agent following `AGENTS.md` |",
        "| Scale bars, color scales & shared controls | `bik-ori` | `Not Assessed` | Inspect raw acquisitions and figure captions |",
        "",
        "## 6. Reproducibility & Privacy Statement",
        "",
        "- **Commands executed**:",
        "  ```bash",
        f"  python3 skills/paper-self-check/scripts/scan.py {report['target']}{' --online' if report['online'] else ''}",
        "  ```",
        "- **Data handling**: Read-only local execution; original manuscript files were not modified. No unpublished prose or raw data was transmitted externally.",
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

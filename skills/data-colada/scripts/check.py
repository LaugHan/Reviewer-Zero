#!/usr/bin/env python3
"""Read-only Data Colada & spreadsheet forensics checks (Python 3.9+ stdlib only)."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, InvalidOperation, localcontext
from itertools import groupby
import json
from pathlib import Path
import random
import re
import xml.etree.ElementTree as ET
import zipfile


CELL_REF_RE = re.compile(r"^([A-Z]+)([0-9]+)$")
FORMULA_REF_RE = re.compile(r"(\$?)([A-Z]+)(\$?)([0-9]+)")
SCI_ID_RE = re.compile(r"^[0-9]+(?:\.[0-9]+)?[Ee]\+[0-9]+$")
GENE_DATE_RE = re.compile(r"^(?:[0-9]{1,2}-(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-[0-9]{1,2})$", re.I)


def parse_decimal(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError("invalid numeric value") from None
    if not value.is_finite() or not -100 <= value.as_tuple().exponent <= 100 or value.adjusted() > 100:
        raise ValueError("non-finite or out-of-range numeric precision")
    return value


def read_csv_cols(path: Path, names: list[str]):
    if len(set(names)) != len(names):
        raise ValueError("column names must be distinct")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, strict=True)
        header = next(reader, [])
        if not header or any(not h.strip() for h in header) or len(header) != len(set(header)):
            raise ValueError(f"{path.name}: header row must be non-empty with unique column names")
        for n in names:
            if n not in header:
                raise ValueError(f"{path.name}: column {n!r} not found")
        idx = [header.index(n) for n in names]
        for row_num, row in enumerate(reader, 2):
            if not row:
                row = [""] * len(header)
            if len(row) != len(header):
                raise ValueError(f"{path.name}: row {row_num} column count does not match header")
            yield row_num, [row[j].strip() for j in idx]


def normalize_formula(formula: str, row_num: int) -> str:
    """Replace relative row numbers with offsets from row_num to compare column formulas."""
    def repl(m: re.Match) -> str:
        c_abs, col, r_abs, r_str = m.groups()
        if r_abs == "$":
            return f"{c_abs}{col}${r_str}"
        delta = int(r_str) - row_num
        return f"{c_abs}{col}[R{delta:+d}]"
    return FORMULA_REF_RE.sub(repl, formula.strip())


def cmd_xlsx_audit(args) -> dict:
    path: Path = args.file
    if not zipfile.is_zipfile(path):
        raise ValueError(f"{path.name}: not a valid .xlsx (zip) archive")

    findings = []
    sheets_checked = 0
    has_calc_chain = False

    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        has_calc_chain = "xl/calcChain.xml" in names

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    parts = [t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"]
                    shared_strings.append("".join(parts))

        sheet_files = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        for sf in sheet_files:
            sheets_checked += 1
            sheet_label = Path(sf).stem
            root = ET.fromstring(zf.read(sf))
            # Collect cells per column: list of (row_num, cell_type, formula_norm_or_None, value_str)
            cols: dict[str, list[tuple[int, str, str | None, str]]] = defaultdict(list)
            for c in root.iter():
                if not (c.tag.endswith("}c") or c.tag == "c"):
                    continue
                ref = c.attrib.get("r", "")
                m = CELL_REF_RE.match(ref)
                if not m:
                    continue
                col_letters, row_str = m.group(1), m.group(2)
                row_num = int(row_str)
                ctype = c.attrib.get("t", "")
                f_el = v_el = None
                for child in c:
                    if child.tag.endswith("}f") or child.tag == "f":
                        f_el = child
                    elif child.tag.endswith("}v") or child.tag == "v":
                        v_el = child
                raw_v = (v_el.text or "").strip() if v_el is not None else ""
                if ctype == "s" and raw_v.isdigit():
                    idx = int(raw_v)
                    val_str = shared_strings[idx] if idx < len(shared_strings) else ""
                else:
                    val_str = raw_v
                formula_norm = None
                if f_el is not None:
                    f_text = (f_el.text or "").strip()
                    if f_text:
                        formula_norm = normalize_formula(f_text, row_num)
                    elif "si" in f_el.attrib:
                        formula_norm = f"__shared_formula_{f_el.attrib['si']}__"
                if formula_norm is not None or val_str != "":
                    cols[col_letters].append((row_num, ctype, formula_norm, val_str))

            for col_letters, entries in sorted(cols.items()):
                # Skip row 1 (header) for body analysis
                body = [e for e in entries if e[0] >= 2]
                if len(body) < 4:
                    continue
                # 1. Formula break / hardcoded constant override detection
                formula_rows = [e for e in body if e[2] is not None]
                if len(formula_rows) >= 3 and len(formula_rows) >= len(body) * 0.5:
                    pat_counts = Counter(e[2] for e in formula_rows)
                    dominant_pat, dom_count = pat_counts.most_common(1)[0]
                    if dom_count >= 3:
                        for row_num, _, f_norm, val_str in body:
                            if f_norm is None and val_str != "":
                                findings.append({
                                    "type": "hardcoded_constant_in_formula_column",
                                    "sheet": sheet_label,
                                    "cell": f"{col_letters}{row_num}",
                                    "dominant_pattern": dominant_pat,
                                })
                            elif f_norm is not None and f_norm != dominant_pat:
                                findings.append({
                                    "type": "formula_pattern_break",
                                    "sheet": sheet_label,
                                    "cell": f"{col_letters}{row_num}",
                                    "dominant_pattern": dominant_pat,
                                    "cell_pattern": f_norm,
                                })
                # 2. Excel type-coercion artifacts (date-like gene names / scientific IDs)
                for row_num, ctype, f_norm, val_str in body:
                    if f_norm is not None:
                        continue
                    if ctype == "s" and GENE_DATE_RE.match(val_str):
                        findings.append({
                            "type": "possible_date_coerced_text",
                            "sheet": sheet_label,
                            "cell": f"{col_letters}{row_num}",
                        })
                    elif ctype == "s" and SCI_ID_RE.match(val_str):
                        findings.append({
                            "type": "scientific_notation_text_id",
                            "sheet": sheet_label,
                            "cell": f"{col_letters}{row_num}",
                        })

    return {
        "institution": "Data Colada / Spreadsheet Forensics",
        "check": "xlsx-audit",
        "file": path.name,
        "sheets_checked": sheets_checked,
        "has_calc_chain": has_calc_chain,
        "calc_chain_note": "calcChain.xml reflects last recalculation order and is NOT an edit history log.",
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Piecewise calculations, summary/total rows at the bottom of a column, or intentional date fields.",
        ],
        "next_step": "Inspect the flagged cells in the original workbook and compare against the earliest raw export.",
    }


def cmd_offset_runs(args) -> dict:
    if args.min_run < 2:
        raise ValueError("--min-run must be >= 2")
    checked = total = 0

    def diffs():
        nonlocal checked, total
        for row_num, (l_txt, r_txt) in read_csv_cols(args.file, [args.left, args.right]):
            total += 1
            if not l_txt or not r_txt:
                yield row_num, None
            else:
                try:
                    a = parse_decimal(l_txt)
                    b = parse_decimal(r_txt)
                except ValueError as exc:
                    raise ValueError(f"{args.file.name} row {row_num}: {exc}") from None
                checked += 1
                yield row_num, a - b

    findings = []
    for diff, grp in groupby(diffs(), key=lambda p: p[1]):
        rows = [r for r, _ in grp]
        if diff is not None and len(rows) >= args.min_run:
            findings.append({
                "start_row": rows[0],
                "end_row": rows[-1],
                "run_length": len(rows),
                "constant_diff": str(diff),
            })
    if checked == 0:
        raise ValueError("no complete numeric pairs found")
    return {
        "institution": "Data Colada / Science Detective",
        "check": "offset-runs",
        "file": args.file.name,
        "left": args.left,
        "right": args.right,
        "rows_comparable": checked,
        "rows_total": total,
        "min_run": args.min_run,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Shared baseline subtraction, unit conversion, derived columns, or coarse sensor quantization.",
        ],
        "next_step": "Check column definitions, unrounded source records, and whether rows are genuinely paired by sample ID.",
    }


def cmd_terminal_digits(args) -> dict:
    cols = [args.value] + ([args.group] if args.group else [])
    grouped: dict[str, list[str]] = defaultdict(list)
    for row_num, cells in read_csv_cols(args.file, cols):
        val_txt = cells[0]
        if not val_txt:
            continue
        # Validate numeric
        try:
            parse_decimal(val_txt)
        except ValueError as exc:
            raise ValueError(f"{args.file.name} row {row_num} column {args.value}: {exc}") from None
        grp_key = cells[1] if args.group else "__all__"
        grouped[grp_key].append(val_txt)

    if not grouped:
        raise ValueError("no numeric values found")

    summaries = {}
    for g, vals in sorted(grouped.items()):
        n = len(vals)
        int_parts = [v.split(".")[0].lstrip("+-") for v in vals]
        last_digits = Counter(v[-1] for v in vals if v[-1].isdigit())
        end_0 = sum(1 for ip in int_parts if ip.endswith("0"))
        end_00 = sum(1 for ip in int_parts if ip.endswith("00"))
        end_000 = sum(1 for ip in int_parts if ip.endswith("000"))
        summaries[g] = {
            "n": n,
            "ends_0_pct": round(100.0 * end_0 / n, 2),
            "ends_00_pct": round(100.0 * end_00 / n, 2),
            "ends_000_pct": round(100.0 * end_000 / n, 2),
            "last_digit_counts": {str(d): last_digits.get(str(d), 0) for d in range(10)},
        }

    # Flag only if multiple groups show a large shift (>= 15 percentage points) in 00-ending rate
    findings = []
    group_keys = list(summaries.keys())
    if len(group_keys) >= 2:
        for i in range(len(group_keys)):
            for j in range(i + 1, len(group_keys)):
                g1, g2 = group_keys[i], group_keys[j]
                if summaries[g1]["n"] >= 10 and summaries[g2]["n"] >= 10:
                    diff_00 = abs(summaries[g1]["ends_00_pct"] - summaries[g2]["ends_00_pct"])
                    diff_0 = abs(summaries[g1]["ends_0_pct"] - summaries[g2]["ends_0_pct"])
                    if diff_00 >= 15.0 or diff_0 >= 25.0:
                        findings.append({
                            "group_a": g1,
                            "group_b": g2,
                            "ends_0_pct_diff": round(diff_0, 2),
                            "ends_00_pct_diff": round(diff_00, 2),
                        })

    return {
        "institution": "Data Colada (#98)",
        "check": "terminal-digits",
        "file": args.file.name,
        "column": args.value,
        "group_col": args.group,
        "groups": summaries,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Instrument resolution, rounding rules, or switching between manual self-report and automated logging.",
        ],
        "next_step": "Compare recording instruments and entry protocols across batches before interpreting rounding shifts.",
    }


def mean_duplicate_count(values: list[str]) -> float:
    counts = Counter(values)
    return sum(counts[v] for v in values) / len(values)


def cmd_value_clustering(args) -> dict:
    raw_vals = []
    for row_num, (txt,) in read_csv_cols(args.file, [args.value]):
        if not txt:
            continue
        try:
            parse_decimal(txt)
        except ValueError as exc:
            raise ValueError(f"{args.file.name} row {row_num} column {args.value}: {exc}") from None
        raw_vals.append(txt)
    if len(raw_vals) < 5:
        raise ValueError("need at least 5 numeric values for value-clustering")

    obs_mdc = mean_duplicate_count(raw_vals)
    # Check if values have fractional parts for Data Colada #77 integer/decimal permutation
    parts = [v.partition(".") for v in raw_vals]
    has_decimals = any(p[1] == "." for p in parts)
    perm_p = None
    perm_mean = None
    if has_decimals and args.permutations > 0:
        rng = random.Random(args.seed)
        ints = [p[0] for p in parts]
        fracs = [p[2] for p in parts]
        ge = 0
        acc = 0.0
        for _ in range(args.permutations):
            shuffled = fracs[:]
            rng.shuffle(shuffled)
            synth = [f"{a}.{b}" if b else a for a, b in zip(ints, shuffled)]
            m = mean_duplicate_count(synth)
            acc += m
            if m >= obs_mdc:
                ge += 1
        perm_mean = round(acc / args.permutations, 4)
        perm_p = round((ge + 1) / (args.permutations + 1), 4)

    flagged = 1 if (perm_p is not None and perm_p <= 0.01 and obs_mdc > 1.2) else 0
    return {
        "institution": "Data Colada (#77)",
        "check": "value-clustering",
        "file": args.file.name,
        "column": args.value,
        "n": len(raw_vals),
        "unique_values": len(set(raw_vals)),
        "mean_duplicate_count": round(obs_mdc, 4),
        "permutation_mean": perm_mean,
        "permutation_p": perm_p,
        "permutations": args.permutations if has_decimals else 0,
        "seed": args.seed,
        "flagged": flagged,
        "benign_explanations": [
            "Detection limits, discrete measurement scales, ceiling/floor effects, or non-exchangeable integer and decimal parts.",
        ],
        "next_step": "Verify measurement precision, detection bounds, and whether decimal digits are independent of integer parts.",
    }


def format_text(res: dict) -> str:
    lines = [f"[{res['institution']} / {res['check']}] file={res['file']} flagged={res['flagged']}"]
    if res["check"] == "xlsx-audit":
        lines.append(f"  sheets={res['sheets_checked']} calcChain={res['has_calc_chain']} ({res['calc_chain_note']})")
        for f in res["findings"]:
            lines.append(f"  - {f['sheet']}!{f['cell']}: {f['type']}")
    elif res["check"] == "offset-runs":
        for f in res["findings"]:
            lines.append(
                f"  - rows {f['start_row']}-{f['end_row']} ({f['run_length']} consecutive rows): "
                f"{res['left']} - {res['right']} = {f['constant_diff']}"
            )
    elif res["check"] == "terminal-digits":
        for g, s in res["groups"].items():
            lines.append(
                f"  - group={g} (n={s['n']}): ends_0={s['ends_0_pct']}%, ends_00={s['ends_00_pct']}%, ends_000={s['ends_000_pct']}%"
            )
    elif res["check"] == "value-clustering":
        lines.append(
            f"  - n={res['n']} unique={res['unique_values']} mean_dup_count={res['mean_duplicate_count']} "
            f"(perm_mean={res['permutation_mean']}, perm_p={res['permutation_p']})"
        )
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Data Colada & spreadsheet forensics checks (offline, stdlib-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("xlsx-audit", help="Inspect .xlsx XML for formula breaks, calcChain, and type coercion")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_xlsx_audit)

    p = sub.add_parser("offset-runs", help="Detect consecutive rows with identical (left - right) offset")
    p.add_argument("file", type=Path)
    p.add_argument("left")
    p.add_argument("right")
    p.add_argument("--min-run", type=int, default=3)
    p.set_defaults(func=cmd_offset_runs)

    p = sub.add_parser("terminal-digits", help="Analyze terminal digits and round-number shares across batches")
    p.add_argument("file", type=Path)
    p.add_argument("value")
    p.add_argument("--group", default=None, help="Optional batch/wave grouping column")
    p.set_defaults(func=cmd_terminal_digits)

    p = sub.add_parser("value-clustering", help="Mean duplicate-value count with decimal-shuffling reference")
    p.add_argument("file", type=Path)
    p.add_argument("value")
    p.add_argument("--permutations", type=int, default=500)
    p.add_argument("--seed", type=int, default=42)
    p.set_defaults(func=cmd_value_clustering)

    args = parser.parse_args(argv)
    try:
        with localcontext() as ctx:
            ctx.prec = 240
            res = args.func(args)
    except (OSError, ValueError, csv.Error, ET.ParseError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

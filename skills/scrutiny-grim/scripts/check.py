#!/usr/bin/env python3
"""Exact GRIM, GRIMMER, and DEBIT granularity checks (Python 3.9+ stdlib only)."""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from math import ceil, floor, isqrt
from pathlib import Path
import re


NUM_RE = re.compile(r"^[+-]?[0-9]+(?:\.[0-9]+)?$")


def parse_fixed(text: str, label: str) -> tuple[Fraction, int]:
    text = text.strip()
    if not NUM_RE.fullmatch(text):
        raise ValueError(f"{label} must be a plain decimal preserving trailing zeros (e.g., 2.50)")
    digits = len(text.partition(".")[2])
    try:
        dec = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"invalid {label}") from None
    return Fraction(dec), digits


def grim_bounds(n: int, mean_str: str, items: int = 1) -> tuple[int, int]:
    if n <= 0 or items <= 0:
        raise ValueError("n and items must be positive integers")
    mean_val, digits = parse_fixed(mean_str, "mean")
    denom = n * items
    half = Fraction(1, 2 * 10**digits)
    lo = ceil(denom * (mean_val - half))
    hi = floor(denom * (mean_val + half))
    return lo, hi


def cmd_grim(args) -> dict:
    lo, hi = grim_bounds(args.n, args.mean, args.items)
    consistent = lo <= hi
    return {
        "institution": "scrutiny / Brown & Heathers",
        "check": "grim",
        "n": args.n,
        "items": args.items,
        "mean": args.mean,
        "consistent": consistent,
        "feasible_sum_range": [lo, hi] if consistent else None,
        "flagged": 0 if consistent else 1,
        "benign_explanations": [
            "Missing item responses, non-integer measurements, weighted averages, or a typo in reported n.",
        ],
        "next_step": "Verify exact denominator n, item count, and missing-data handling from raw records.",
    }


def cmd_grim_csv(args) -> dict:
    findings = []
    checked = 0
    with args.file.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, strict=True)
        header = next(reader, [])
        if not header or args.n_col not in header or args.mean_col not in header:
            raise ValueError(f"{args.file.name}: required columns {args.n_col!r} and {args.mean_col!r} not found")
        ni = header.index(args.n_col)
        mi = header.index(args.mean_col)
        for row_num, row in enumerate(reader, 2):
            if not row or len(row) != len(header):
                continue
            n_txt, m_txt = row[ni].strip(), row[mi].strip()
            if not n_txt or not m_txt:
                continue
            n_val = int(n_txt)
            lo, hi = grim_bounds(n_val, m_txt, args.items)
            checked += 1
            if lo > hi:
                findings.append({"row": row_num, "n": n_val, "mean": m_txt, "items": args.items})
    return {
        "institution": "scrutiny / Brown & Heathers",
        "check": "grim-csv",
        "file": args.file.name,
        "rows_checked": checked,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Missing responses, continuous metrics, weighted averages, or sample-size mismatch.",
        ],
        "next_step": "Verify effective n and scale granularity for each flagged row.",
    }


def min_integer_sum_of_squares(total: int, n: int) -> int:
    """Exact minimum sum(x_i^2) for n integers x_i with sum(x_i) == total."""
    q, r = divmod(total, n)
    return (n - r) * q * q + r * (q + 1) * (q + 1)


def cmd_grimmer(args) -> dict:
    if args.n <= 1:
        raise ValueError("n must be >= 2 for GRIMMER")
    if args.items <= 0:
        raise ValueError("items must be a positive integer")
    lo_s, hi_s = grim_bounds(args.n, args.mean, args.items)
    sd_val, sd_digits = parse_fixed(args.sd, "sd")
    if sd_val < 0:
        raise ValueError("sd must be non-negative")
    sd_half = Fraction(1, 2 * 10**sd_digits)
    sd_lo = max(Fraction(0), sd_val - sd_half)
    sd_hi = sd_val + sd_half

    denom = args.n if args.pop else (args.n - 1)
    # Scaling by items: if each participant score is y_i = z_i / items with integer z_i,
    # sum(y_i) = S / items, and sum(z_i^2) = items^2 * sum(y_i^2).
    # For sample/pop variance: sd^2 * denom = sum(y_i^2) - (S/items)^2 / n
    # => sum(z_i^2) = items^2 * denom * sd^2 + S^2 / n.
    feasible_pairs = []
    scale2 = args.items * args.items
    if lo_s <= hi_s:
        for s_val in range(lo_s, hi_s + 1):
            base = Fraction(s_val * s_val, args.n)
            min_ss_int = min_integer_sum_of_squares(s_val, args.n)
            ss_lo_exact = scale2 * denom * (sd_lo * sd_lo) + base
            ss_hi_exact = scale2 * denom * (sd_hi * sd_hi) + base
            cand_lo = max(min_ss_int, ceil(ss_lo_exact))
            cand_hi = floor(ss_hi_exact)
            # Parity requirement: sum(z_i^2) == sum(z_i) (mod 2)
            parity = s_val & 1
            if (cand_lo & 1) != parity:
                cand_lo += 1
            if cand_lo <= cand_hi:
                feasible_pairs.append({"sum": s_val, "min_sum_sq": cand_lo, "max_sum_sq": cand_hi})
    consistent = bool(feasible_pairs)
    reason = "consistent" if consistent else (
        "mean fails GRIM granularity" if lo_s > hi_s else "no integer sum-of-squares with valid parity matches reported SD"
    )
    return {
        "institution": "scrutiny / Allard (GRIMMER)",
        "check": "grimmer",
        "n": args.n,
        "items": args.items,
        "mean": args.mean,
        "sd": args.sd,
        "sd_type": "population" if args.pop else "sample",
        "consistent": consistent,
        "reason": reason,
        "feasible_count": len(feasible_pairs),
        "flagged": 0 if consistent else 1,
        "benign_explanations": [
            "Population SD (n) vs. sample SD (n-1), standard error (SE) reported as SD, missing items, or non-integer scores.",
        ],
        "next_step": "Check whether SD uses n or n-1, confirm SD vs. SE, and verify unrounded raw scores.",
    }


def cmd_debit(args) -> dict:
    if args.n <= 1:
        raise ValueError("n must be >= 2 for DEBIT")
    mean_val, m_digits = parse_fixed(args.mean, "mean")
    sd_val, s_digits = parse_fixed(args.sd, "sd")
    if mean_val < 0 or mean_val > 1:
        raise ValueError("binary mean must be between 0 and 1")
    if sd_val < 0:
        raise ValueError("sd must be non-negative")
    m_half = Fraction(1, 2 * 10**m_digits)
    s_half = Fraction(1, 2 * 10**s_digits)
    k_lo = max(0, ceil(args.n * (mean_val - m_half)))
    k_hi = min(args.n, floor(args.n * (mean_val + m_half)))
    sd_lo = max(Fraction(0), sd_val - s_half)
    sd_hi = sd_val + s_half
    sd_lo_sq = sd_lo * sd_lo
    sd_hi_sq = sd_hi * sd_hi
    denom = args.n * args.n if args.pop else args.n * (args.n - 1)

    feasible_k = []
    for k in range(k_lo, k_hi + 1):
        var = Fraction(k * (args.n - k), denom)
        if sd_lo_sq <= var <= sd_hi_sq:
            feasible_k.append(k)
    consistent = bool(feasible_k)
    return {
        "institution": "scrutiny / Heathers & Brown (DEBIT)",
        "check": "debit",
        "n": args.n,
        "mean": args.mean,
        "sd": args.sd,
        "sd_type": "population" if args.pop else "sample",
        "consistent": consistent,
        "feasible_k": feasible_k,
        "flagged": 0 if consistent else 1,
        "benign_explanations": [
            "Non-binary coding, missing observations, population vs. sample SD, or SE reported as SD.",
        ],
        "next_step": "Confirm binary 0/1 coding, effective n, and SD denominator.",
    }


def format_text(res: dict) -> str:
    header = f"[{res['institution']} / {res['check']}]"
    if res["check"] == "grim":
        status = f"CONSISTENT (sum in {res['feasible_sum_range']})" if res["consistent"] else "INCONSISTENT (no feasible integer sum)"
        return f"{header} n={res['n']} items={res['items']} mean={res['mean']}: {status}\n  Next step: {res['next_step']}"
    if res["check"] == "grim-csv":
        lines = [f"{header} file={res['file']} checked={res['rows_checked']} flagged={res['flagged']}"]
        for f in res["findings"]:
            lines.append(f"  - row {f['row']}: n={f['n']}, mean={f['mean']} (no feasible integer sum)")
        lines.append(f"  Next step: {res['next_step']}")
        return "\n".join(lines)
    if res["check"] == "grimmer":
        status = f"CONSISTENT ({res['feasible_count']} feasible sum(s))" if res["consistent"] else f"INCONSISTENT ({res['reason']})"
        return f"{header} n={res['n']} mean={res['mean']} sd={res['sd']} ({res['sd_type']}): {status}\n  Next step: {res['next_step']}"
    status = f"CONSISTENT (feasible count k={res['feasible_k']})" if res["consistent"] else "INCONSISTENT (no binary count matches mean & SD)"
    return f"{header} n={res['n']} mean={res['mean']} sd={res['sd']} ({res['sd_type']}): {status}\n  Next step: {res['next_step']}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GRIM / GRIMMER / DEBIT exact granularity checks (offline, stdlib-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("grim", help="GRIM test for a single reported mean")
    p.add_argument("n", type=int)
    p.add_argument("mean")
    p.add_argument("--items", type=int, default=1)
    p.set_defaults(func=cmd_grim)

    p = sub.add_parser("grim-csv", help="Batch GRIM test over a CSV table")
    p.add_argument("file", type=Path)
    p.add_argument("n_col")
    p.add_argument("mean_col")
    p.add_argument("--items", type=int, default=1)
    p.set_defaults(func=cmd_grim_csv)

    p = sub.add_parser("grimmer", help="GRIMMER test for reported (n, mean, sd)")
    p.add_argument("n", type=int)
    p.add_argument("mean")
    p.add_argument("sd")
    p.add_argument("--items", type=int, default=1)
    p.add_argument("--pop", action="store_true", help="Use population SD denominator (n) instead of sample (n-1)")
    p.set_defaults(func=cmd_grimmer)

    p = sub.add_parser("debit", help="DEBIT test for binary (0/1) (n, mean, sd)")
    p.add_argument("n", type=int)
    p.add_argument("mean")
    p.add_argument("sd")
    p.add_argument("--pop", action="store_true", help="Use population SD denominator (n) instead of sample (n-1)")
    p.set_defaults(func=cmd_debit)

    args = parser.parse_args(argv)
    try:
        res = args.func(args)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

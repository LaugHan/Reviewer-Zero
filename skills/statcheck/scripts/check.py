#!/usr/bin/env python3
"""Offline APA statistical reporting consistency checker (statcheck port, Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re


# --- Exact pure-Python cumulative tail probabilities (stdlib only) ---

def _betacf(a: float, b: float, x: float) -> float:
    """Lentz's continued fraction for regularized incomplete beta I_x(a, b)."""
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc_reg(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def gammaincc_reg(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x) = 1 - P(a, x)."""
    if x <= 0.0:
        return 1.0
    if x < a + 1.0:
        # Series representation for P(a, x)
        ap = a
        summ = 1.0 / a
        delta = summ
        for _ in range(300):
            ap += 1.0
            delta *= x / ap
            summ += delta
            if abs(delta) < abs(summ) * 1.0e-12:
                break
        p = summ * math.exp(-x + a * math.log(x) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p))
    # Continued fraction for Q(a, x)
    fpmin = 1.0e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1.0e-12:
            break
    q = math.exp(-x + a * math.log(x) - math.lgamma(a)) * h
    return max(0.0, min(1.0, q))


def p_t_two_tailed(t_val: float, df: float) -> float:
    x = df / (df + t_val * t_val)
    return betainc_reg(df / 2.0, 0.5, x)


def p_f(f_val: float, df1: float, df2: float) -> float:
    if f_val <= 0.0:
        return 1.0
    x = df2 / (df2 + df1 * f_val)
    return betainc_reg(df2 / 2.0, df1 / 2.0, x)


def p_chi2(x2_val: float, df: float) -> float:
    if x2_val <= 0.0:
        return 1.0
    return gammaincc_reg(df / 2.0, x2_val / 2.0)


def p_z_two_tailed(z_val: float) -> float:
    return math.erfc(abs(z_val) / math.sqrt(2.0))


def p_r_two_tailed(r_val: float, df: float) -> float:
    r_abs = abs(r_val)
    if r_abs >= 1.0:
        return 0.0
    t_val = r_abs * math.sqrt(df / (1.0 - r_abs * r_abs))
    return p_t_two_tailed(t_val, df)


# --- APA regex extraction ---

NUM = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
P_CLAUSE = r"p\s*([=<>≤≥])\s*(" + NUM + r")"

PATTERNS = [
    ("t", re.compile(r"\bt\s*\(\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*(" + NUM + r")\s*,\s*" + P_CLAUSE, re.I)),
    ("F", re.compile(r"\bF\s*\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*(" + NUM + r")\s*,\s*" + P_CLAUSE)),
    ("r", re.compile(r"\br\s*\(\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*(" + NUM + r")\s*,\s*" + P_CLAUSE)),
    ("z", re.compile(r"\bz\s*=\s*(" + NUM + r")\s*,\s*" + P_CLAUSE, re.I)),
    ("chi2", re.compile(r"(?:\bchi2|\bX\^?2|χ2|χ²)\s*\(\s*(\d+(?:\.\d+)?)(?:\s*,\s*[Nn]\s*=\s*\d+)?\s*\)\s*=\s*(" + NUM + r")\s*,\s*" + P_CLAUSE)),
]


def decimals_of(num_str: str) -> int:
    return len(num_str.partition(".")[2])


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError("PDF scanning requires pypdf (pip install pypdf)") from None
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="replace")


def p_interval(test_type: str, stat_str: str, dfs: tuple[float, ...], one_tailed: bool = False) -> tuple[float, float]:
    val = float(stat_str)
    d = decimals_of(stat_str)
    half = 0.5 * (10.0 ** (-d))
    lo_s, hi_s = val - half, val + half

    def eval_p(s: float) -> float:
        if test_type == "t":
            p = p_t_two_tailed(s, dfs[0])
            return p / 2.0 if one_tailed else p
        if test_type == "F":
            return p_f(max(0.0, s), dfs[0], dfs[1])
        if test_type == "r":
            p = p_r_two_tailed(max(-0.9999999, min(0.9999999, s)), dfs[0])
            return p / 2.0 if one_tailed else p
        if test_type == "z":
            p = p_z_two_tailed(s)
            return p / 2.0 if one_tailed else p
        if test_type == "chi2":
            return p_chi2(max(0.0, s), dfs[0])
        raise ValueError(test_type)

    candidates = [eval_p(lo_s), eval_p(val), eval_p(hi_s)]
    if lo_s <= 0.0 <= hi_s and test_type in ("t", "r", "z"):
        candidates.append(eval_p(0.0))
    return min(candidates), max(candidates)


def is_consistent(comp: str, rep_str: str, p_lo: float, p_hi: float) -> bool:
    rep = float(rep_str)
    d = decimals_of(rep_str)
    p_half = 0.5 * (10.0 ** (-d))
    if comp == "=":
        return not (p_hi < rep - p_half - 1e-12 or p_lo > rep + p_half + 1e-12)
    if comp in ("<", "≤"):
        return p_lo <= rep + 1e-12
    if comp in (">", "≥"):
        return p_hi >= rep - 1e-12
    return False


def cmd_scan(args) -> dict:
    text = extract_text(args.file)
    tests_found = []
    findings = []

    for test_type, pat in PATTERNS:
        for m in pat.finditer(text):
            line_num = text.count("\n", 0, m.start()) + 1
            if test_type == "F":
                df1, df2 = float(m.group(1)), float(m.group(2))
                stat_str, comp, p_str = m.group(3), m.group(4), m.group(5)
                dfs = (df1, df2)
            elif test_type == "z":
                stat_str, comp, p_str = m.group(1), m.group(2), m.group(3)
                dfs = ()
            else:
                df1 = float(m.group(1))
                stat_str, comp, p_str = m.group(2), m.group(3), m.group(4)
                dfs = (df1,)

            if any(df <= 0 for df in dfs):
                continue
            p_val_rep = float(p_str)
            if p_val_rep < 0.0 or p_val_rep > 1.0:
                continue

            p_lo, p_hi = p_interval(test_type, stat_str, dfs, one_tailed=False)
            p_exact = p_interval(test_type, stat_str, dfs, one_tailed=False)
            # Point estimate at reported stat
            val_num = float(stat_str)
            if test_type == "t":
                point_p = p_t_two_tailed(val_num, dfs[0])
            elif test_type == "F":
                point_p = p_f(val_num, dfs[0], dfs[1])
            elif test_type == "r":
                point_p = p_r_two_tailed(val_num, dfs[0])
            elif test_type == "z":
                point_p = p_z_two_tailed(val_num)
            else:
                point_p = p_chi2(val_num, dfs[0])

            consistent_two = is_consistent(comp, p_str, p_lo, p_hi)
            consistent_one = False
            if not consistent_two and test_type in ("t", "r", "z"):
                o_lo, o_hi = p_interval(test_type, stat_str, dfs, one_tailed=True)
                consistent_one = is_consistent(comp, p_str, o_lo, o_hi)

            rep_sig = (p_val_rep < args.alpha) if comp in ("=", "<", "≤") else False
            comp_sig = point_p < args.alpha
            decision_error = (not consistent_two) and (rep_sig != comp_sig)

            entry = {
                "line": line_num,
                "raw": m.group(0),
                "test": test_type,
                "df": list(dfs),
                "stat": stat_str,
                "reported_comp": comp,
                "reported_p": p_str,
                "computed_p_two_tailed": round(point_p, 6),
                "consistent_two_tailed": consistent_two,
                "consistent_if_one_tailed": consistent_one,
                "decision_error_at_alpha": decision_error,
            }
            tests_found.append(entry)
            if not consistent_two:
                findings.append(entry)

    findings.sort(key=lambda x: x["line"])
    return {
        "institution": "statcheck (Nuijten & Epskamp)",
        "check": "scan",
        "file": args.file.name,
        "alpha": args.alpha,
        "tests_detected": len(tests_found),
        "flagged": len(findings),
        "decision_errors": sum(1 for f in findings if f["decision_error_at_alpha"]),
        "findings": findings,
        "benign_explanations": [
            "One-tailed hypothesis tests, multiple-comparison corrections (Bonferroni/Holm/FDR), or robust/adjusted degrees of freedom.",
        ],
        "next_step": "Check the Methods section for one-tailed testing or p-value adjustments, and recompute from the statistical output.",
    }


def format_text(res: dict) -> str:
    lines = [
        f"[{res['institution']} / {res['check']}] file={res['file']} "
        f"detected={res['tests_detected']} flagged={res['flagged']} decision_errors={res['decision_errors']}"
    ]
    for f in res["findings"]:
        flags = []
        if f["decision_error_at_alpha"]:
            flags.append("DECISION_ERROR")
        if f["consistent_if_one_tailed"]:
            flags.append("matches_one_tailed")
        tag = f" [{' | '.join(flags)}]" if flags else ""
        lines.append(
            f"  - line {f['line']}: {f['raw']} -> computed two-tailed p={f['computed_p_two_tailed']:.6g}{tag}"
        )
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="statcheck-style APA statistical reporting checker (offline, stdlib-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help="Scan a text/LaTeX/PDF file for APA statistical reporting inconsistencies")
    p.add_argument("file", type=Path)
    p.add_argument("--alpha", type=float, default=0.05, help="Significance threshold for decision-error flagging (default 0.05)")
    p.set_defaults(func=cmd_scan)

    args = parser.parse_args(argv)
    try:
        res = args.func(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

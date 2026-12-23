#!/usr/bin/env python3
"""Read-only INSPECT-SR & IPD Integrity Tool checks (Python 3.9+ stdlib only)."""

from __future__ import annotations

import argparse
import csv
from datetime import date
import json
import math
from pathlib import Path
import re


RULE_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(<=|>=|<|>|==|!=)\s*([+-]?\d+(?:\.\d+)?)\s*$")
DATE_RULE_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(<=|<)\s*([A-Za-z0-9_.\-]+)\s*$")


def cmd_flow_check(args) -> dict:
    data = json.loads(args.file.read_text(encoding="utf-8"))
    findings = []

    enrolled = data.get("enrolled")
    pre_excluded = data.get("excluded_before_allocation", 0)
    arms = data.get("arms", [])
    if not isinstance(arms, list) or not arms:
        raise ValueError("flow JSON must contain a non-empty 'arms' list")

    alloc_sum = sum(int(a["allocated"]) for a in arms)
    if enrolled is not None and (int(enrolled) - int(pre_excluded) != alloc_sum):
        findings.append({
            "stage": "enrollment_to_allocation",
            "expected": int(enrolled) - int(pre_excluded),
            "actual_sum_allocated": alloc_sum,
            "delta": alloc_sum - (int(enrolled) - int(pre_excluded)),
        })

    for arm in arms:
        name = str(arm.get("name", "unnamed"))
        alloc = int(arm["allocated"])
        lost = int(arm.get("lost", 0))
        excl = int(arm.get("excluded_analysis", 0))
        analyzed = int(arm["analyzed"])
        expected = alloc - lost - excl
        if expected != analyzed:
            findings.append({
                "stage": f"arm:{name}",
                "allocated": alloc,
                "lost": lost,
                "excluded_analysis": excl,
                "expected_analyzed": expected,
                "reported_analyzed": analyzed,
                "delta": analyzed - expected,
            })

    return {
        "institution": "BMJ / Cochrane INSPECT-SR (Check 4.6)",
        "check": "flow-check",
        "file": args.file.name,
        "arms_checked": len(arms),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Different analysis sets (ITT vs. per-protocol), crossover designs, or multiple endpoints with distinct denominators.",
        ],
        "next_step": "Cross-check the CONSORT flow diagram against per-endpoint analysis denominators and exclusion logs.",
    }


def eval_numeric_op(val: float, op: str, target: float) -> bool:
    if op == ">=":
        return val >= target
    if op == "<=":
        return val <= target
    if op == ">":
        return val > target
    if op == "<":
        return val < target
    if op == "==":
        return val == target
    if op == "!=":
        return val != target
    raise ValueError(f"unsupported operator: {op}")


def cmd_constraint_check(args) -> dict:
    num_rules = []
    for r in args.rule:
        m = RULE_RE.match(r)
        if not m:
            raise ValueError(f"invalid --rule {r!r}; expected format like 'age>=18'")
        num_rules.append((m.group(1), m.group(2), float(m.group(3)), r.strip()))

    date_rules = []
    for dr in args.date_order:
        m = DATE_RULE_RE.match(dr)
        if not m:
            raise ValueError(f"invalid --date-order {dr!r}; expected format like 'start_date<=end_date'")
        date_rules.append((m.group(1), m.group(2), m.group(3), dr.strip()))

    if not num_rules and not date_rules:
        raise ValueError("specify at least one --rule or --date-order")

    findings = []
    rows_checked = 0
    with args.file.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        for col, _, _, _ in num_rules:
            if col not in header:
                raise ValueError(f"{args.file.name}: column {col!r} not found")
        for c1, _, c2, _ in date_rules:
            if c1 not in header or c2 not in header:
                raise ValueError(f"{args.file.name}: date columns {c1!r}/{c2!r} not found")

        for row_num, row in enumerate(reader, 2):
            rows_checked += 1
            for col, op, target, raw_rule in num_rules:
                txt = (row.get(col) or "").strip()
                if not txt:
                    continue
                try:
                    val = float(txt)
                except ValueError:
                    findings.append({"row": row_num, "column": col, "rule": raw_rule, "issue": "non_numeric_value"})
                    continue
                if not eval_numeric_op(val, op, target):
                    findings.append({"row": row_num, "column": col, "rule": raw_rule, "value": txt})
            for c1, op, c2, raw_rule in date_rules:
                t1 = (row.get(c1) or "").strip()
                t2 = (row.get(c2) or "").strip()
                if not t1 or not t2:
                    continue
                try:
                    d1 = date.fromisoformat(t1[:10])
                    d2 = date.fromisoformat(t2[:10])
                except ValueError:
                    findings.append({"row": row_num, "rule": raw_rule, "issue": "invalid_iso_date"})
                    continue
                ok = (d1 <= d2) if op == "<=" else (d1 < d2)
                if not ok:
                    findings.append({"row": row_num, "rule": raw_rule, "issue": "date_order_violation"})

    return {
        "institution": "BMJ INSPECT-SR (4.1) / IPD Integrity Tool",
        "check": "constraint-check",
        "file": args.file.name,
        "rows_checked": rows_checked,
        "rules_checked": len(num_rules) + len(date_rules),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Date de-identification shifts, sentinel missing-value codes (e.g., -99), unit differences, or IRB-approved eligibility waivers.",
        ],
        "next_step": "Verify flagged row numbers against the data dictionary, protocol version, and raw timestamps.",
    }


def cmd_runs_test(args) -> dict:
    seq = []
    with args.file.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        if args.column not in header:
            raise ValueError(f"{args.file.name}: column {args.column!r} not found")
        for row in reader:
            val = (row.get(args.column) or "").strip()
            if val:
                seq.append(val)

    uniq = sorted(set(seq))
    if len(uniq) != 2:
        raise ValueError(f"column {args.column!r} must contain exactly 2 distinct non-empty values (found {len(uniq)})")
    a_val, b_val = uniq
    n1 = sum(1 for x in seq if x == a_val)
    n2 = sum(1 for x in seq if x == b_val)
    if n1 < 5 or n2 < 5:
        raise ValueError("need at least 5 observations in each binary category for normal-approximation runs test")

    runs = 1 + sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1])
    n = n1 + n2
    expected = 1.0 + (2.0 * n1 * n2) / n
    var = (2.0 * n1 * n2 * (2.0 * n1 * n2 - n)) / (n * n * (n - 1.0))
    sd = math.sqrt(var)
    z = (runs - expected) / sd if sd > 0 else 0.0
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    flagged = 1 if p_val < args.alpha else 0
    direction = "excess_clustering" if runs < expected else "excess_alternation"

    return {
        "institution": "IPD Integrity Tool (Check 2.1)",
        "check": "runs-test",
        "file": args.file.name,
        "column": args.column,
        "n": n,
        "counts": {a_val: n1, b_val: n2},
        "observed_runs": runs,
        "expected_runs": round(expected, 4),
        "z": round(z, 4),
        "p_two_tailed": round(p_val, 6),
        "direction": direction,
        "flagged": flagged,
        "benign_explanations": [
            "Data sorted by group/value before export, site-batched entry, or permuted-block randomization.",
        ],
        "next_step": "Confirm that row order reflects true chronological enrollment/recording order before interpreting runs.",
    }


def format_text(res: dict) -> str:
    lines = [f"[{res['institution']} / {res['check']}] file={res['file']} flagged={res['flagged']}"]
    if res["check"] == "flow-check":
        for f in res["findings"]:
            lines.append(f"  - {f['stage']}: delta={f['delta']} ({f})")
    elif res["check"] == "constraint-check":
        for f in res["findings"]:
            lines.append(f"  - row {f['row']}: violated {f['rule']} ({f.get('issue', f.get('value', ''))})")
    elif res["check"] == "runs-test":
        lines.append(
            f"  - n={res['n']} runs={res['observed_runs']} expected={res['expected_runs']} "
            f"z={res['z']} p={res['p_two_tailed']} ({res['direction']})"
        )
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="INSPECT-SR & IPD Integrity Tool checks (offline, stdlib-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("flow-check", help="Check participant/sample flow conservation from JSON counts")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_flow_check)

    p = sub.add_parser("constraint-check", help="Validate CSV rows against explicit eligibility and date rules")
    p.add_argument("file", type=Path)
    p.add_argument("--rule", action="append", default=[], help="Numeric constraint, e.g. 'age>=18'")
    p.add_argument("--date-order", action="append", default=[], help="ISO date order, e.g. 'start<=end'")
    p.set_defaults(func=cmd_constraint_check)

    p = sub.add_parser("runs-test", help="Wald-Wolfowitz runs test on an ordered binary CSV column")
    p.add_argument("file", type=Path)
    p.add_argument("column")
    p.add_argument("--alpha", type=float, default=0.01)
    p.set_defaults(func=cmd_runs_test)

    args = parser.parse_args(argv)
    try:
        res = args.func(args)
    except (OSError, ValueError, KeyError, json.JSONDecodeError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

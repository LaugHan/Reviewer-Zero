#!/usr/bin/env python3
"""Read-only numerical irregularity checks reproducing ETH Zurich SRI Lab workflows.

Python 3.9+. Offline by default. Uses stdlib with optional numpy and pypdf.
"""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation, localcontext
import json
import math
from pathlib import Path
import random
import re
import sys

try:
    import numpy as np
except ImportError:
    np = None

DEFAULT_SEEDS = list(range(0, 101)) + [123, 1234, 2024, 2025, 2026, 2027]


def parse_decimal(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError("invalid numeric value; use plain decimal or scientific notation") from None
    if not value.is_finite() or not -100 <= value.as_tuple().exponent <= 100 or value.adjusted() > 100:
        raise ValueError("non-finite or out-of-range numeric precision")
    return value


def read_csv_columns(path: Path, names: list[str]):
    if len(set(names)) != len(names):
        raise ValueError("column names must be distinct")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, strict=True)
        header = next(reader, [])
        if not header or any(not h.strip() for h in header) or len(header) != len(set(header)):
            raise ValueError(f"{path.name}: header row must be non-empty with unique column names")
        for name in names:
            if name not in header:
                raise ValueError(f"{path.name}: column {name!r} not found")
        idx = [header.index(n) for n in names]
        for row_num, row in enumerate(reader, 2):
            if not row:
                row = [""] * len(header)
            if len(row) != len(header):
                raise ValueError(f"{path.name}: row {row_num} column count does not match header")
            yield row_num, [row[j].strip() for j in idx]


def read_all_numeric_columns(path: Path) -> dict[str, list[float]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, strict=True)
        header = next(reader, [])
        if not header or any(not h.strip() for h in header) or len(header) != len(set(header)):
            raise ValueError(f"{path.name}: header row must be non-empty with unique column names")
        raw_cols: dict[str, list[str]] = {h: [] for h in header}
        for row_num, row in enumerate(reader, 2):
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"{path.name}: row {row_num} column count does not match header")
            for h, cell in zip(header, row):
                raw_cols[h].append(cell.strip())
    numeric: dict[str, list[float]] = {}
    for h, cells in raw_cols.items():
        if not cells:
            continue
        vals: list[float] = []
        ok = True
        for c in cells:
            try:
                v = float(c)
                if not math.isfinite(v):
                    ok = False
                    break
                vals.append(v)
            except ValueError:
                ok = False
                break
        if ok and len(vals) >= 3:
            numeric[h] = vals
    return numeric


def pearson_and_affine(x: list[float], y: list[float]) -> tuple[float, float, float, float]:
    """Return (r, slope, intercept, mae) for linear fit y ≈ slope*x + intercept."""
    n = len(x)
    if n != len(y) or n < 3:
        return 0.0, 0.0, 0.0, float("inf")
    mx = sum(x) / n
    my = sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 1e-18 or syy <= 1e-18:
        return 0.0, 0.0, 0.0, float("inf")
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    r = sxy / math.sqrt(sxx * syy)
    slope = sxy / sxx
    intercept = my - slope * mx
    mae = sum(abs(b - (slope * a + intercept)) for a, b in zip(x, y)) / n
    return r, slope, intercept, mae


def second_diff(series: list[float]) -> list[float]:
    return [series[i + 2] - 2.0 * series[i + 1] + series[i] for i in range(len(series) - 2)]


def generate_prng_series(family: str, seed: int, length: int) -> list[float]:
    if family == "python_random_gauss":
        rng = random.Random(seed)
        return [rng.gauss(0.0, 1.0) for _ in range(length)]
    if family == "python_random_uniform":
        rng = random.Random(seed)
        return [rng.random() for _ in range(length)]
    if np is None:
        raise ValueError(f"PRNG family {family!r} requires numpy")
    if family == "np_default_rng_normal":
        return np.random.default_rng(seed).standard_normal(length).tolist()
    if family == "np_default_rng_uniform":
        return np.random.default_rng(seed).uniform(0.0, 1.0, length).tolist()
    if family == "np_random_state_normal":
        return np.random.RandomState(seed).randn(length).tolist()
    if family == "np_random_state_uniform":
        return np.random.RandomState(seed).uniform(0.0, 1.0, length).tolist()
    raise ValueError(f"unknown PRNG family: {family}")


def extract_pdf_vector_bundles(pdf_path: Path, page_num: int | None = None, min_points: int = 20) -> list[dict]:
    """Extract equal-length vector curve bundles from one or all PDF pages."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDF vector extraction requires pypdf (pip install pypdf)") from None

    reader = PdfReader(str(pdf_path))
    if page_num is not None:
        if page_num < 1 or page_num > len(reader.pages):
            raise ValueError(f"page {page_num} out of range (1..{len(reader.pages)})")
        page_indices = [page_num - 1]
    else:
        page_indices = list(range(len(reader.pages)))

    coord_re = re.compile(rb"([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([ml])\b")
    bundles: list[dict] = []
    for pidx in page_indices:
        page = reader.pages[pidx]
        streams: list[tuple[str, bytes]] = []
        contents = page.get_contents()
        if contents is not None:
            try:
                streams.append(("page", contents.get_data()))
            except Exception:
                pass
        resources = page.get("/Resources") or {}
        xobjs = resources.get("/XObject") or {}
        for name, ref in xobjs.items():
            try:
                obj = ref.get_object()
                if obj.get("/Subtype") == "/Form":
                    streams.append((str(name), obj.get_data()))
            except Exception:
                continue

        for stream_name, data in streams:
            raw_paths: list[list[float]] = []
            current: list[float] = []
            for line in data.splitlines():
                m = coord_re.search(line)
                if not m:
                    continue
                y_val = float(m.group(2))
                op = m.group(3)
                if op == b"m":
                    if len(current) >= min_points:
                        raw_paths.append(current)
                    current = [y_val]
                else:
                    current.append(y_val)
            if len(current) >= min_points:
                raw_paths.append(current)

            by_len: dict[int, list[list[float]]] = {}
            for p in raw_paths:
                # Skip flat constant lines (axes, gridlines, zero lines)
                if max(p) - min(p) <= 1e-6:
                    continue
                by_len.setdefault(len(p), []).append(p)
            for length, paths in sorted(by_len.items()):
                bundles.append({
                    "page": pidx + 1,
                    "stream": stream_name,
                    "length": length,
                    "curves": paths,
                })
    return bundles


def cmd_prng_pdf(args) -> dict:
    """Generic multi-page PDF vector-plot PRNG fingerprinting (no paper-specific formulas)."""
    if np is None:
        raise ValueError("prng-pdf requires numpy (pip install numpy)")
    bundles = extract_pdf_vector_bundles(args.file, page_num=args.page, min_points=args.min_points)
    seeds = parse_seed_spec(args.seeds) if args.seeds else list(range(0, 51)) + [123, 1234, 2024, 2025, 2026, 2027]
    families = ["np_default_rng_normal", "np_random_state_normal", "python_random_gauss"]

    findings = []
    bundles_checked = 0

    for bundle in bundles:
        curves = np.asarray(bundle["curves"], dtype=float)
        n_curves, length = curves.shape
        if n_curves < 1 or length < args.min_points:
            continue
        bundles_checked += 1

        # Build normalized candidate signal rows:
        # 1) 2nd differences of each curve (eliminates linear/smooth trends)
        diff2 = np.diff(curves, n=2, axis=1)
        # 2) If bundle has multiple curves, also compute differences against candidate reference curves
        #    (e.g., bold vs. fine curves; skip step 0 in case of shared origin)
        offset_rows = []
        offset_pairs = []
        if 2 <= n_curves <= 40:
            # Test each curve against other curves that share a very close starting y or sit in the same group
            # Sample up to 64 pairs prioritizing last-N curves as references (common matplotlib draw order) and first-N
            ref_indices = list(range(max(0, n_curves - 8), n_curves)) + list(range(min(6, n_curves)))
            seen_refs = []
            for ri in ref_indices:
                if ri not in seen_refs:
                    seen_refs.append(ri)
            for ci in range(n_curves):
                for ri in seen_refs:
                    if ci == ri:
                        continue
                    d = curves[ci, 1:] - curves[ri, 1:]
                    if np.std(d) > 1e-6:
                        offset_rows.append(d)
                        offset_pairs.append((ci, ri))
                    if len(offset_rows) >= 500:
                        break
                if len(offset_rows) >= 500:
                    break

        # Helper to z-normalize rows safely
        def norm_rows(mat: np.ndarray) -> np.ndarray:
            mu = mat.mean(axis=1, keepdims=True)
            sd = mat.std(axis=1, keepdims=True)
            sd = np.where(sd < 1e-12, 1.0, sd)
            return (mat - mu) / sd

        diff2_norm = norm_rows(diff2)
        off_mat = np.asarray(offset_rows, dtype=float) if offset_rows else None
        off_norm = norm_rows(off_mat) if off_mat is not None else None

        n_chunks = max(n_curves, 8)
        best_hit = None
        corr_thresh = args.threshold if length >= 30 else max(args.threshold, 0.95)

        for family in families:
            for seed in seeds:
                total_draws = n_chunks * length
                if family == "np_default_rng_normal":
                    stream = np.random.default_rng(seed).standard_normal((n_chunks, length))
                elif family == "np_random_state_normal":
                    stream = np.random.RandomState(seed).randn(n_chunks, length)
                else:
                    prng = random.Random(seed)
                    stream = np.array([prng.gauss(0.0, 1.0) for _ in range(total_draws)], dtype=float).reshape(n_chunks, length)

                # Check A: offset curves vs. raw stream slices [:, 1:] (detects noise even under smooth positive damping)
                if off_norm is not None:
                    s_off = stream[:, 1:]
                    s_off_norm = norm_rows(s_off)
                    corr_mat = np.abs((off_norm @ s_off_norm.T) / s_off.shape[1])
                    max_idx = np.unravel_index(int(np.argmax(corr_mat)), corr_mat.shape)
                    max_r = float(corr_mat[max_idx])
                    if max_r >= corr_thresh:
                        # Count how many distinct curves in this bundle match distinct chunks of the SAME seed
                        ci_best, chunk_best = max_idx
                        sign_agree = float(np.mean(np.sign(off_mat[ci_best]) == np.sign(s_off[chunk_best])))
                        sign_agree = max(sign_agree, 1.0 - sign_agree)
                        matched_curves = set()
                        for row_i in range(corr_mat.shape[0]):
                            if float(np.max(corr_mat[row_i])) >= corr_thresh:
                                matched_curves.add(offset_pairs[row_i][0])
                        # Control seed comparison
                        ctrl_seed = seed + 1
                        if family == "np_default_rng_normal":
                            c_stream = np.random.default_rng(ctrl_seed).standard_normal((n_chunks, length))[:, 1:]
                        elif family == "np_random_state_normal":
                            c_stream = np.random.RandomState(ctrl_seed).randn(n_chunks, length)[:, 1:]
                        else:
                            cprng = random.Random(ctrl_seed)
                            c_stream = np.array([cprng.gauss(0.0, 1.0) for _ in range(total_draws)], dtype=float).reshape(n_chunks, length)[:, 1:]
                        c_norm = norm_rows(c_stream)
                        c_max_r = float(np.max(np.abs((off_norm[ci_best : ci_best + 1] @ c_norm.T) / s_off.shape[1])))
                        if best_hit is None or max_r > best_hit["max_abs_r"]:
                            best_hit = {
                                "page": bundle["page"],
                                "stream": bundle["stream"],
                                "signal": "curve_offset",
                                "curves_in_bundle": n_curves,
                                "points_per_curve": length,
                                "matched_curves_count": len(matched_curves),
                                "family": family,
                                "seed": seed,
                                "max_abs_r": round(max_r, 6),
                                "sign_agreement": round(sign_agree, 4),
                                "control_seed": ctrl_seed,
                                "control_max_abs_r": round(c_max_r, 6),
                            }

                # Check B: 2nd differences of raw curves vs. 2nd differences of stream chunks
                s_d2 = np.diff(stream, n=2, axis=1)
                s_d2_norm = norm_rows(s_d2)
                d2_corr = np.abs((diff2_norm @ s_d2_norm.T) / s_d2.shape[1])
                d2_idx = np.unravel_index(int(np.argmax(d2_corr)), d2_corr.shape)
                d2_max_r = float(d2_corr[d2_idx])
                if d2_max_r >= corr_thresh:
                    ctrl_seed = seed + 1
                    if family == "np_default_rng_normal":
                        c_d2 = np.diff(np.random.default_rng(ctrl_seed).standard_normal((n_chunks, length)), n=2, axis=1)
                    elif family == "np_random_state_normal":
                        c_d2 = np.diff(np.random.RandomState(ctrl_seed).randn(n_chunks, length), n=2, axis=1)
                    else:
                        cprng = random.Random(ctrl_seed)
                        c_d2 = np.diff(np.array([cprng.gauss(0.0, 1.0) for _ in range(total_draws)], dtype=float).reshape(n_chunks, length), n=2, axis=1)
                    c_d2_r = float(np.max(np.abs((diff2_norm[d2_idx[0] : d2_idx[0] + 1] @ norm_rows(c_d2).T) / s_d2.shape[1])))
                    if best_hit is None or d2_max_r > best_hit["max_abs_r"]:
                        best_hit = {
                            "page": bundle["page"],
                            "stream": bundle["stream"],
                            "signal": "second_diff",
                            "curves_in_bundle": n_curves,
                            "points_per_curve": length,
                            "matched_curves_count": int(np.sum(np.max(d2_corr, axis=1) >= corr_thresh)),
                            "family": family,
                            "seed": seed,
                            "max_abs_r": round(d2_max_r, 6),
                            "control_seed": ctrl_seed,
                            "control_max_abs_r": round(c_d2_r, 6),
                        }

        if best_hit is not None:
            findings.append(best_hit)

    return {
        "institution": "ETH Zurich SRI Lab",
        "check": "prng-pdf",
        "file": args.file.name,
        "bundles_checked": bundles_checked,
        "families_tested": families,
        "seeds_tested": len(seeds),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Conceptual illustrations, synthetic simulations, or scatter jitter legitimately use PRNGs.",
            "Confirm whether the figure caption describes empirical experimental runs and inspect raw logs and plotting scripts.",
        ],
        "next_step": "Trace the flagged figure's curves back to raw training logs and plotting scripts; regenerate the figure from logs if placeholder curves were used.",
    }


def extract_pdf_vector_series(pdf_path: Path, page_num: int, min_points: int = 15) -> list[tuple[str, list[float]]]:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDF vector extraction requires pypdf (pip install pypdf)") from None

    reader = PdfReader(str(pdf_path))
    if page_num < 1 or page_num > len(reader.pages):
        raise ValueError(f"page {page_num} out of range (1..{len(reader.pages)})")
    page = reader.pages[page_num - 1]
    streams: list[tuple[str, bytes]] = []
    contents = page.get_contents()
    if contents is not None:
        streams.append(("page", contents.get_data()))
    resources = page.get("/Resources") or {}
    xobjs = resources.get("/XObject") or {}
    for name, ref in xobjs.items():
        obj = ref.get_object()
        if obj.get("/Subtype") == "/Form":
            streams.append((str(name), obj.get_data()))

    series: list[tuple[str, list[float]]] = []
    coord_re = re.compile(rb"([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([ml])\b")
    for stream_name, data in streams:
        current: list[float] = []
        idx = 0
        for line in data.splitlines():
            m = coord_re.search(line)
            if not m:
                continue
            y_val = float(m.group(2))
            op = m.group(3)
            if op == b"m":
                if len(current) >= min_points:
                    idx += 1
                    series.append((f"p{page_num}:{stream_name}:path{idx}", current))
                current = [y_val]
            else:
                current.append(y_val)
        if len(current) >= min_points:
            idx += 1
            series.append((f"p{page_num}:{stream_name}:path{idx}", current))
    return series


def parse_seed_spec(spec: str) -> list[int]:
    if not spec:
        return list(DEFAULT_SEEDS)
    seeds: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part and not part.startswith("-"):
            a, b = part.split("-", 1)
            seeds.extend(range(int(a), int(b) + 1))
        else:
            seeds.append(int(part))
    return sorted(set(seeds))


def cmd_prng_scan(args) -> dict:
    families = ["python_random_gauss", "python_random_uniform"]
    if np is not None:
        families = [
            "np_default_rng_normal",
            "np_default_rng_uniform",
            "np_random_state_normal",
            "np_random_state_uniform",
            *families,
        ]
    seeds = parse_seed_spec(args.seeds)
    targets: list[tuple[str, list[float]]] = []

    if args.pdf:
        if args.page is None:
            raise ValueError("--page is required when using --pdf")
        targets = extract_pdf_vector_series(args.file, args.page, min_points=args.min_points)
    else:
        cols = read_all_numeric_columns(args.file)
        if args.col:
            if args.col not in cols:
                raise ValueError(f"{args.file.name}: numeric column {args.col!r} not found")
            col_names = [args.col]
        else:
            col_names = [c for c in cols if c != args.ref_col]
        ref_vals = None
        if args.mode == "offset":
            if not args.ref_col or args.ref_col not in cols:
                raise ValueError("--mode offset requires a valid --ref-col")
            ref_vals = cols[args.ref_col]
        for c in col_names:
            vals = cols[c]
            if ref_vals is not None:
                if len(vals) != len(ref_vals):
                    continue
                vals = [a - b for a, b in zip(vals, ref_vals)]
            if args.skip_first > 0:
                vals = vals[args.skip_first :]
            if len(vals) >= args.min_points:
                targets.append((c, vals))

    findings = []
    for label, raw_vals in targets:
        obs = second_diff(raw_vals) if args.mode == "diff2" else raw_vals
        n = len(obs)
        if n < 5:
            continue
        best = None
        for family in families:
            for seed in seeds:
                cand_raw = generate_prng_series(family, seed, n + (2 if args.mode == "diff2" else 0))
                cand = second_diff(cand_raw) if args.mode == "diff2" else cand_raw
                r, slope, intercept, mae = pearson_and_affine(cand, obs)
                score = abs(r)
                if score >= args.threshold:
                    if best is None or score > best["abs_r"]:
                        ctrl_seed = seed + 1 if seed != 99991 else 1
                        ctrl_raw = generate_prng_series(family, ctrl_seed, len(cand_raw))
                        ctrl = second_diff(ctrl_raw) if args.mode == "diff2" else ctrl_raw
                        ctrl_r, _, _, ctrl_mae = pearson_and_affine(ctrl, obs)
                        best = {
                            "series": label,
                            "mode": args.mode,
                            "points": n,
                            "family": family,
                            "seed": seed,
                            "abs_r": round(score, 8),
                            "r": round(r, 8),
                            "affine_slope": round(slope, 6),
                            "affine_intercept": round(intercept, 6),
                            "mae": round(mae, 8),
                            "control_seed": ctrl_seed,
                            "control_abs_r": round(abs(ctrl_r), 6),
                            "control_mae": round(ctrl_mae, 6),
                        }
        if best is not None:
            findings.append(best)

    return {
        "institution": "ETH Zurich SRI Lab",
        "check": "prng-scan",
        "file": args.file.name,
        "mode": args.mode,
        "families_tested": families,
        "seeds_tested": len(seeds),
        "series_checked": len(targets),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Illustrative diagrams, synthetic simulations, and scatter-plot jitter legitimately use PRNGs.",
            "Short series (< 15 points) can produce chance correlations across large seed banks.",
        ],
        "next_step": "Verify whether the figure caption describes empirical runs, and trace the plotted values back to raw training logs and plotting scripts.",
    }


def cmd_table_mean(args) -> dict:
    tolerance = parse_decimal(args.tolerance)
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    n = len(args.runs)
    checked = missing = 0
    findings = []
    for row_num, cells in read_csv_columns(args.file, [args.reported, *args.runs]):
        vals = []
        for col_name, cell in zip([args.reported, *args.runs], cells):
            if not cell:
                vals.append(None)
            else:
                try:
                    vals.append(parse_decimal(cell))
                except ValueError as exc:
                    raise ValueError(f"{args.file.name} row {row_num} column {col_name}: {exc}") from None
        if any(v is None for v in vals):
            missing += 1
            continue
        reported, *runs = vals
        total = sum(runs)
        checked += 1
        mean_diff = abs(total - n * reported)
        outside_range = reported < min(runs) or reported > max(runs)
        if mean_diff > tolerance * n or outside_range:
            findings.append({
                "row": row_num,
                "reported": str(reported),
                "recomputed_mean": f"{total / n:.12g}",
                "run_min": str(min(runs)),
                "run_max": str(max(runs)),
                "outside_run_range": outside_range,
            })
    if checked == 0:
        raise ValueError("no complete numeric rows found to recompute")
    return {
        "institution": "ETH Zurich SRI Lab",
        "check": "table-mean",
        "file": args.file.name,
        "reported_col": args.reported,
        "run_cols": args.runs,
        "tolerance": str(tolerance),
        "rows_checked": checked,
        "rows_missing": missing,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Weighted averages, macro vs. micro averaging, EWMA smoothing order, or reporting best-of-N instead of mean.",
        ],
        "next_step": "Check table/figure caption definitions, smoothing formulas, and unrounded run logs.",
    }


def cmd_curve_scale(args) -> dict:
    cols = read_all_numeric_columns(args.file)
    names = sorted(cols.keys())
    checked_pairs = 0
    findings = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = cols[names[i]], cols[names[j]]
            if len(a) != len(b) or len(a) < args.min_points:
                continue
            checked_pairs += 1
            r, slope, intercept, mae = pearson_and_affine(a, b)
            if abs(r) >= args.threshold:
                findings.append({
                    "col_a": names[i],
                    "col_b": names[j],
                    "points": len(a),
                    "r": round(r, 8),
                    "affine_slope": round(slope, 6),
                    "affine_intercept": round(intercept, 6),
                    "mae": round(mae, 8),
                })
    return {
        "institution": "ETH Zurich SRI Lab",
        "check": "curve-scale",
        "file": args.file.name,
        "pairs_checked": checked_pairs,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Unit conversions, normalized/derived metrics, monotonic step indices, or deterministic schedules.",
        ],
        "next_step": "Confirm whether the two columns represent independent runs or deterministic transformations of the same series.",
    }


def cmd_baseline_diff(args) -> dict:
    def load_indexed(path: Path):
        data = {}
        for row_num, (key, val) in read_csv_columns(path, [args.key, args.value]):
            if not key or key in data:
                raise ValueError(f"{path.name}: row {row_num} has empty or duplicate key in column {args.key!r}")
            try:
                num = parse_decimal(val) if val else None
            except ValueError as exc:
                raise ValueError(f"{path.name} row {row_num} column {args.value}: {exc}") from None
            data[key] = (row_num, num)
        if not data:
            raise ValueError(f"{path.name}: no data rows found")
        return data

    before = load_indexed(args.before)
    after = load_indexed(args.after)
    checked = changed = missing = 0
    findings = []
    for key in sorted(before.keys() | after.keys()):
        if key not in before:
            findings.append({"status": "only_in_reported", "reported_row": after[key][0]})
        elif key not in after:
            findings.append({"status": "only_in_original", "original_row": before[key][0]})
        else:
            r1, v1 = before[key]
            r2, v2 = after[key]
            if v1 is None or v2 is None:
                missing += 1
                findings.append({"status": "missing_value", "original_row": r1, "reported_row": r2})
            else:
                checked += 1
                if v1 != v2:
                    changed += 1
                    findings.append({
                        "status": "changed",
                        "original_row": r1,
                        "reported_row": r2,
                        "original": str(v1),
                        "reported": str(v2),
                        "delta": str(v2 - v1),
                    })
    return {
        "institution": "ETH Zurich SRI Lab",
        "check": "baseline-diff",
        "original_file": args.before.name,
        "reported_file": args.after.name,
        "key_col": args.key,
        "value_col": args.value,
        "comparable": checked,
        "changed": changed,
        "missing": missing,
        "unmatched": len(before.keys() ^ after.keys()),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Re-running baselines under unified compute budgets, dataset splits, or metric definitions.",
        ],
        "next_step": "Verify whether the paper states baseline scores were copied from original papers or re-run under new settings.",
    }


def format_text(res: dict) -> str:
    lines = [f"[{res['institution']} / {res['check']}] file={res.get('file', res.get('reported_file', ''))} flagged={res['flagged']}"]
    for f in res["findings"]:
        if res["check"] == "prng-scan":
            lines.append(
                f"  - series={f['series']} ({f['mode']}, n={f['points']}): matched {f['family']}(seed={f['seed']}) "
                f"|r|={f['abs_r']}, mae={f['mae']} (control seed={f['control_seed']}: |r|={f['control_abs_r']})"
            )
        elif res["check"] == "prng-pdf":
            extra = f", sign_match={f['sign_agreement']}" if "sign_agreement" in f else ""
            lines.append(
                f"  - page {f['page']} {f['stream']} ({f['curves_in_bundle']} curves x {f['points_per_curve']} pts, "
                f"{f['signal']}): {f['matched_curves_count']} curve(s) matched {f['family']}(seed={f['seed']}) "
                f"max|r|={f['max_abs_r']}{extra} (control seed={f['control_seed']}: max|r|={f['control_max_abs_r']})"
            )
        elif res["check"] == "table-mean":
            note = " [OUTSIDE MIN-MAX]" if f["outside_run_range"] else ""
            lines.append(
                f"  - row {f['row']}: reported={f['reported']}, recomputed={f['recomputed_mean']} "
                f"(range [{f['run_min']}, {f['run_max']}]){note}"
            )
        elif res["check"] == "curve-scale":
            lines.append(
                f"  - {f['col_a']} vs {f['col_b']} (n={f['points']}): r={f['r']}, "
                f"y ≈ {f['affine_slope']}*x + {f['affine_intercept']} (mae={f['mae']})"
            )
        elif res["check"] == "baseline-diff":
            if f["status"] == "changed":
                lines.append(
                    f"  - orig row {f['original_row']} -> reported row {f['reported_row']}: "
                    f"{f['original']} -> {f['reported']} (delta {f['delta']})"
                )
            elif f["status"] == "only_in_original":
                lines.append(f"  - only in original row {f['original_row']}")
            elif f["status"] == "only_in_reported":
                lines.append(f"  - only in reported row {f['reported_row']}")
            else:
                lines.append(f"  - orig row {f['original_row']} -> reported row {f['reported_row']}: missing value")
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ETH Zurich SRI Lab numerical irregularity checks (offline, read-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prng-scan", help="Scan curves/offsets/2nd-diffs against common PRNG families and seeds")
    p.add_argument("file", type=Path)
    p.add_argument("--pdf", action="store_true", help="Extract vector curve paths from a PDF page instead of reading CSV")
    p.add_argument("--page", type=int, help="1-based PDF page number (with --pdf)")
    p.add_argument("--col", help="Target CSV column (default: all numeric columns)")
    p.add_argument("--ref-col", help="Reference CSV column for --mode offset")
    p.add_argument("--mode", choices=("raw", "offset", "diff2"), default="raw")
    p.add_argument("--skip-first", type=int, default=0, help="Skip initial N points (e.g. shared origin step 0)")
    p.add_argument("--seeds", default="", help="Comma-separated seeds or ranges, e.g. 0-100,2026")
    p.add_argument("--threshold", type=float, default=0.999, help="Minimum |r| to flag (default 0.999)")
    p.add_argument("--min-points", type=int, default=15, help="Minimum series length (default 15)")
    p.set_defaults(func=cmd_prng_scan)

    p = sub.add_parser("prng-pdf", help="Scan all (or one) PDF pages for PRNG-generated vector curve bundles")
    p.add_argument("file", type=Path)
    p.add_argument("--page", type=int, default=None, help="Optional 1-based page number (default: scan all pages)")
    p.add_argument("--seeds", default="", help="Comma-separated seeds or ranges (default 0-50,123,1234,2024-2027)")
    p.add_argument("--threshold", type=float, default=0.85, help="Minimum |r| for n>=30 (default 0.85)")
    p.add_argument("--min-points", type=int, default=20, help="Minimum points per vector curve (default 20)")
    p.set_defaults(func=cmd_prng_pdf)

    p = sub.add_parser("table-mean", help="Recompute equal-weight averages and check min-max bounds")
    p.add_argument("file", type=Path)
    p.add_argument("reported")
    p.add_argument("runs", nargs="+")
    p.add_argument("--tolerance", default="0", help="Absolute rounding tolerance")
    p.set_defaults(func=cmd_table_mean)

    p = sub.add_parser("curve-scale", help="Detect near-exact linear/affine rescaling between CSV columns")
    p.add_argument("file", type=Path)
    p.add_argument("--threshold", type=float, default=0.9999)
    p.add_argument("--min-points", type=int, default=10)
    p.set_defaults(func=cmd_curve_scale)

    p = sub.add_parser("baseline-diff", help="Keyed comparison between original and reported baseline CSVs")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("key")
    p.add_argument("value")
    p.set_defaults(func=cmd_baseline_diff)

    args = parser.parse_args(argv)
    try:
        with localcontext() as ctx:
            ctx.prec = 240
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

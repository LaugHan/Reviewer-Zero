---
name: scrutiny-grim
description: Reproduces exact granularity consistency tests (GRIM, GRIMMER, DEBIT) from Brown & Heathers, Allard, and Lukas Jung's scrutiny R package using exact rational arithmetic.
---

# GRIM / GRIMMER / DEBIT (`scrutiny`) · Granularity Self-Check

Reproduce the mathematical granularity tests used in forensic meta-science to check whether reported summary statistics (`n`, `mean`, `SD`) can actually arise from discrete integer or binary measurements.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `grim` | Auto Script | Checks whether a reported mean is achievable from `n` integer scores at the displayed decimal precision | `n`, `mean` (or CSV via `grim-csv`) | `python3 scripts/check.py grim 12 3.25` |
| `grimmer` | Auto Script | Checks whether `(n, mean, sd)` is jointly achievable from `n` integer scores (parity + sum-of-squares bounds) | `n`, `mean`, `sd` | `python3 scripts/check.py grimmer 12 3.25 1.14` |
| `debit` | Auto Script | Checks whether `(n, mean, sd)` is jointly achievable from binary (`0`/`1`) data | `n`, `mean`, `sd` | `python3 scripts/check.py debit 20 0.45 0.51` |

## Workflow

1. Preserve exact trailing zeros from the paper (e.g., pass `2.50`, not `2.5`, because precision determines the rounding interval).
2. Run the matching test:
   ```bash
   python3 scripts/check.py grim 3 2.50
   python3 scripts/check.py grimmer 10 3.40 1.26
   python3 scripts/check.py debit 20 0.45 0.51
   python3 scripts/check.py grim-csv summary_table.csv n mean --items 1
   ```
   Add `--json` for machine-readable output.
3. Verify assumptions before treating any failure as an error:
   - Non-integer measurements, missing item responses, weighted averages, or typographical errors in `n` break the integer-sum assumption.
   - Check whether the reported SD uses sample (`n - 1`, default) or population (`n`, pass `--pop`) denominator.

See [sources.md](sources.md) for primary papers and reproduction scope.

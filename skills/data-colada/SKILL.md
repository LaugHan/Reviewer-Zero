---
name: data-colada
description: Reproduces published spreadsheet and distribution integrity checks from Data Colada (Simonsohn, Nelson, Simmons) and companion spreadsheet forensics: XLSX formula breaks, Excel type coercion, constant-offset runs, terminal-digit shifts, and duplicate-value clustering.
---

# Data Colada · Spreadsheet & Distribution Self-Check

Reproduce the spreadsheet and raw-data checks documented by Data Colada (Uri Simonsohn, Leif Nelson, Joe Simmons) and companion spreadsheet-forensics literature (Ziemann et al., UK DESNZ QA guidance, Science Detective) on your own CSV/XLSX source data tables.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `xlsx-audit` | Auto Script | Inspects `.xlsx` XML directly (no Excel required) for column formula breaks / constant overrides, `calcChain.xml` metadata, and Excel type-coercion artifacts (date-coerced IDs, lost leading zeros) | XLSX | `python3 scripts/check.py xlsx-audit source_data.xlsx` |
| `offset-runs` | Auto Script | Detects consecutive rows where `left - right` is strictly constant (preserving blanks as run breaks) | CSV | `python3 scripts/check.py offset-runs table.csv colA colB --min-run 3` |
| `terminal-digits` | Auto Script | Computes terminal-digit and round-number (`0`, `00`, `000`) shares, optionally split by batch/wave | CSV | `python3 scripts/check.py terminal-digits table.csv value --group batch` |
| `value-clustering` | Auto Script | Computes mean duplicate-value count and compares against a permutation reference shuffling integer and fractional parts | CSV | `python3 scripts/check.py value-clustering table.csv value --permutations 500` |

## Workflow

1. Run offline, read-only checks directly on your `.xlsx` workbooks or exported `.csv` tables:
   ```bash
   python3 scripts/check.py xlsx-audit workbook.xlsx
   python3 scripts/check.py offset-runs table.csv col_a col_b --min-run 3
   python3 scripts/check.py terminal-digits table.csv odometer --group wave
   python3 scripts/check.py value-clustering table.csv measurement
   ```
   Add `--json` for structured output.
2. Interpret flags carefully against benign causes:
   - Formula breaks can reflect legitimate piecewise rules or manual edge-case handling; inspect the original formula history.
   - `calcChain.xml` is rewritten whenever Excel recalculates a workbook and **cannot** be treated as an edit log.
   - Constant offsets can result from shared baseline calibration, derived columns, or unit shifts.
   - Terminal-digit or value clustering can arise from instrument step sizes, detection limits, or switching from manual entry to automated import.

See [sources.md](sources.md) for primary Data Colada posts and reproduction scope.

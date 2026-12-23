---
name: eth-sri
description: Reproduces the published numerical-irregularity checks from ETH Zurich's SRI Lab (ICLR 2027 report): multi-PRNG curve/scatter fingerprinting, affine curve rescaling, summary-table arithmetic recomputation, and baseline table comparison.
---

# ETH Zurich SRI Lab · Numerical Irregularity Self-Check

Reproduce the core numerical checks documented by ETH Zurich's Secure, Reliable, and Intelligent Systems (SRI) Lab in *Numerical Irregularities in ICLR 2027 Submissions* (Dec 2026) on your own manuscript, tables, and plots before submission or during post-publication verification.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `prng-pdf` | Auto Script | Scans all (or one) PDF pages for equal-length vector curve bundles and tests curve offsets and 2nd differences against multi-PRNG streams (`np.random.default_rng`, `RandomState`, `random.Random`) + control seeds | Vector PDF | `python3 scripts/check.py prng-pdf paper.pdf` |
| `prng-scan` | Auto Script | Tests CSV curves, curve offsets, or 2nd-order differences against common PRNG families and common seeds | CSV or vector PDF | `python3 scripts/check.py prng-scan data.csv --col y` |
| `table-mean` | Auto Script | Recomputes equal-weight averages from run columns and flags means outside `[min, max]` | CSV | `python3 scripts/check.py table-mean table.csv avg r1 r2 r3 --tolerance 0.005` |
| `curve-scale` | Auto Script | Checks whether two curves are near-exact affine rescalings ($y_2 \approx a y_1 + b$) of each other | CSV | `python3 scripts/check.py curve-scale curves.csv` |
| `baseline-diff` | Auto Script | Aligns reported baseline scores against original source tables by key | 2 CSVs | `python3 scripts/check.py baseline-diff original.csv reported.csv task score` |
| Vector plot & claim audit | Agent-Assisted | Verifies plotted training curves trace back to raw logs, and checks whether text claims depend on unverified curves | PDF + logs | Manual / Agent review |

## Workflow

1. **Run deterministic scripts first (offline, read-only).**
   - For training curves exported to CSV (or embedded as vector paths in a PDF page):
     ```bash
     python3 scripts/check.py prng-scan assets/example_curves.csv --col fine_seed7 --ref-col bold --mode offset
     python3 scripts/check.py prng-scan paper.pdf --pdf --page 9 --mode diff2
     ```
   - For result tables with reported averages across runs or benchmarks:
     ```bash
     python3 scripts/check.py table-mean table.csv avg run1 run2 run3 --tolerance 0.005
     ```
   - For cross-curve scaling and baseline comparison:
     ```bash
     python3 scripts/check.py curve-scale curves.csv
     python3 scripts/check.py baseline-diff baseline_orig.csv baseline_paper.csv benchmark score
     ```
   Add `--json` to any command for structured output.
2. **Always pair any candidate match with a control seed.**
   `prng-scan` automatically evaluates a control seed alongside every flagged candidate so match quality can be judged against chance correlation.
3. **Verify against raw artifacts before drawing conclusions.**
   - Never treat a PRNG match or arithmetic difference as proof of intent.
   - Legitimate simulations, conceptual schematic plots, jittered scatter plots, weighted averages, smoothing orders, or re-run baselines can trigger flags.
   - Always check raw training logs, plotting scripts, and figure captions.

## Output Format

Report findings in four neutral fields:
1. **Location & Check** (`eth-sri / <check>`, file, page/row/column)
2. **Observation** (recomputed value, correlation/MAE, control-seed result)
3. **Benign Explanations** (simulation/schematic plot, smoothing order, weighted average, re-run baseline)
4. **Recommended Action** (verify raw log, regenerate plot from logs, clarify caption or update table)

See [sources.md](sources.md) for primary references and exact reproduction scope.

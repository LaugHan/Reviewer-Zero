# Sources & Reproduction Scope · ETH Zurich SRI Lab

## Primary Institutional Sources

- **ETH Zurich SRI Lab** (N. Mündler, J. Dekoninck, M. Vechev, 2026-12-18). *Numerical Irregularities in ICLR 2027 Submissions*. <https://eth-sri.github.io/blog/iclr2027-irregularities>
  - PRNG-reconstructed training curves (Agent-Reflex): <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq>
  - Second-difference noise matching (BRIDGE): <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-t09qJcvW7h>
  - Scatter coordinate & PRNG offset check (AIS-Bench): <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-RT78MFtfKQ>
  - Summary-table arithmetic recomputation (SAPO Table 2): <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-JCbLToErpJ>
  - Cross-figure affine scaling: <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-Ov5aermY35>
  - Baseline comparison against original tables: <https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-6vvzb6nMSe>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `prng-scan` (multi-PRNG fingerprinting) | Clean-room implementation from public report | Tests `numpy.random.default_rng` (PCG64 normal & uniform), `numpy.random.RandomState` (MT19937 normal & uniform), and Python `random.Random` (gauss & random) across raw values, offsets, and 2nd differences over configurable common seeds. Does not include SRI's private full-conference crawler, full seed dictionary, or LLM triage pipeline. |
| `table-mean` | Exact | Uses exact `Decimal` arithmetic to verify equal-weight means and flags means outside `[min, max]`. |
| `curve-scale` | Exact linear/affine check | Computes exact pairwise Pearson correlation and least-squares affine fit $(y_2 \approx a y_1 + b)$. |
| `baseline-diff` | Exact | Keyed comparison preserving leading zeros; never echoes record identifiers. |

## Benign Explanations & False-Positive Boundaries

- **Synthetic / illustrative figures**: Conceptual diagrams, toy simulations, and scatter-plot jitter legitimately use PRNGs. Confirm whether the caption presents the figure as empirical training data.
- **Short series**: Very short sequences ($< 15$ points) can produce spurious high correlations across large seed banks; require longer series or out-of-sample curve validation.
- **Smoothing & aggregation**: EWMA smoothing, weighted averages, or macro vs. micro aggregation can legitimately differ from equal-weight row means.
- **Re-run baselines**: Differences against published baseline tables are expected if baselines were re-run under a unified budget or updated codebase; ensure captions state whether numbers are copied or re-run.

# Sources & Reproduction Scope · GRIM / GRIMMER / DEBIT (`scrutiny`)

## Primary Sources

- **GRIM**: N. J. L. Brown & J. A. J. Heathers (2017). *The GRIM Test: A Simple Technique Detects Numerous Anomalies in the Reporting of Results in Psychology*. Social Psychological and Personality Science. <https://doi.org/10.1177/1948550616673876>
- **GRIMMER**: A. Allard (2018). *Analytic-error: GRIMMER test for standard deviations*. <https://lhdjung.github.io/scrutiny/reference/grimmer.html>
- **DEBIT**: J. A. J. Heathers & N. J. L. Brown (2019). *DEBIT: A Simple Consistency Test for Binary Data*. <https://lhdjung.github.io/scrutiny/reference/debit.html>
- **`scrutiny` R package**: L. Jung. <https://lhdjung.github.io/scrutiny/>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `grim` / `grim-csv` | Exact | Uses exact `Fraction` arithmetic over rounding bounds `[mean - 0.5*10^-d, mean + 0.5*10^-d]` (inclusive at both boundaries to avoid false positives from banker's vs. half-up rounding). Supports multi-item integer scales (`--items`). |
| `grimmer` | Exact | Enumerates feasible integer sums `S`, enforces exact integer parity ($\sum x_i^2 \equiv S \pmod 2$), and tests feasible sum-of-squares against the exact minimum integer sum-of-squares $(n-r)q^2 + r(q+1)^2$. Does not enforce upper/lower scale bounds (SPRITE). |
| `debit` | Exact | Enumerates feasible binary counts $k \in [0, n]$ matching the rounded mean and checks whether the exact binary SD falls within the reported SD's rounding interval. |

## Benign Explanations & False-Positive Boundaries

- Missing values on individual items or participants (effective denominator differs from reported `n`).
- Weighted means, imputed scores, or continuous covariates.
- Population (`n`) vs. sample (`n - 1`) standard deviation, or reporting standard error (SE) mislabeled as SD.
- Passing GRIM/GRIMMER/DEBIT only proves mathematical consistency; it does not prove data authenticity.

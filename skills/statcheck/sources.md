# Sources & Reproduction Scope · statcheck

## Primary Institutional Sources

- **Nuijten, M. B., Hartgerink, C. H. J., van Assen, M. A. L. M., Epskamp, S., & Wicherts, J. M. (2016)**. *The prevalence of statistical reporting errors in psychology (1985–2013)*. Behavior Research Methods, 48(4), 1205–1226. <https://doi.org/10.3758/s13428-015-0664-2>
- **Official `statcheck` R package**: <https://github.com/MicheleNuijten/statcheck>
- **Companion effect-size check development (`escicheck`)**: <https://github.com/giladfeldman/escicheck>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `t`, `F`, `r`, `z`, `χ²` *p*-value recomputation | Exact (stdlib math) | Uses exact regularized incomplete beta ($I_x(a,b)$) and upper incomplete gamma ($Q(a,x)$) continued fractions plus `math.erfc` (zero external dependencies; cross-validated against `scipy.stats`). Evaluates the full rounding interval of the reported statistic (`stat ± 0.5*10^-d`) and the reported *p*-value. |
| APA regex parser | Clean-room Python port | Covers standard APA reporting forms (`t(df) = x, p = y`, `F(df1, df2) = x, p < y`, `r(df) = x, p = y`, `z = x, p = y`, `chi2/χ²/X^2(df) = x, p = y`). Non-standard phrasing or tables without inline APA syntax are skipped. |

## Benign Explanations & False-Positive Boundaries

- **One-tailed tests**: Two-tailed recomputation will differ by a factor of 2; output explicitly indicates when one-tailed *p* is consistent.
- **Adjusted *p*-values**: Bonferroni, Holm, Benjamini-Hochberg, or Huynh-Feldt/Greenhouse-Geisser adjustments legitimately yield different *p*-values than raw unadjusted formulas.
- **Unparsed formats**: Zero detected tests means no APA-formatted strings matched, not that all statistics are verified.

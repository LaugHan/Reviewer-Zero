# Sources & Reproduction Scope · BMJ INSPECT-SR & IPD Integrity Tool

## Primary Institutional Sources

- **INSPECT-SR** (University of Manchester, Cochrane, international collaboration, *The BMJ*): <https://inspect-sr.com/>
  - Check 2.1 (Ethics / Governance): <https://inspect-sr.com/chapters/check_2_1.html>
  - Check 2.3 (Protocol / Registration): <https://inspect-sr.com/chapters/check_2_3.html>
  - Checks 2.4–2.5 (Timeline / Feasibility): <https://inspect-sr.com/chapters/check_2_4.html>, <https://inspect-sr.com/chapters/check_2_5.html>
  - Check 4.1 (Row-level constraints): <https://inspect-sr.com/chapters/check_4_1.html>
  - Check 4.2 (Randomization / Baseline balance): <https://inspect-sr.com/chapters/check_4_2.html>
  - Check 4.6 (Participant flow conservation): <https://inspect-sr.com/chapters/check_4_6.html>
- **IPD Integrity Tool** (*Research Synthesis Methods*): <https://doi.org/10.1002/jrsm.1738>
- **COMPare Trials Project**: <https://www.compare-trials.org/project>
- **SuperPlots & Experimental Units**: Lord et al. (<https://pmc.ncbi.nlm.nih.gov/articles/PMC7265319/>), Lazic et al. (<https://pubmed.ncbi.nlm.nih.gov/29617358/>)
- **ML Leakage & Baseline Comparability**: Kapoor & Narayanan (<https://arxiv.org/abs/2207.07048>), CMU ML Blog (<https://blog.ml.cmu.edu/2020/08/31/3-baselines/>), NeurIPS Paper Checklist (<https://neurips.cc/public/guides/PaperChecklist>)

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `flow-check` | Exact arithmetic conservation | Checks `enrolled - excluded_before_alloc == sum(allocated)` and per-arm `allocated - lost - excluded_analysis == analyzed`. |
| `constraint-check` | Exact rule validation | Evaluates numeric bounds (`col>=v`, `col<=v`, `col>v`, `col<v`) and ISO date ordering (`col_a<=col_b`) without echoing participant IDs. |
| `runs-test` | Exact Wald-Wolfowitz normal approximation | Computes observed runs vs. expected runs and two-tailed normal $z$/$p$ for binary sequences ($n_1 \ge 5, n_2 \ge 5$). |
| Governance / ML design items | Structured checklist | Requires external institutional records, codebases, or registrations and cannot be reliably decided by scripts alone. |

## Benign Explanations & False-Positive Boundaries

- **Flow differences**: Multiple primary endpoints with different analysis sets (ITT vs. per-protocol) or crossover designs legitimately have different denominators.
- **Constraint triggers**: Date de-identification shifts, sentinel missing codes (e.g., `-99`), timezone offsets, or IRB-approved protocol waivers.
- **Runs test**: Files sorted by value, site-batched data entry, or permuted-block randomization intentionally alter run counts; skip if true enrollment order is unavailable.

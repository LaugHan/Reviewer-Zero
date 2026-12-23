---
name: statcheck
description: Reproduces statcheck (Nuijten & Epskamp) internal consistency checks for APA-style statistical results (t, F, r, z, chi-square) by recomputing exact p-values from reported test statistics and degrees of freedom.
---

# statcheck · Statistical Reporting Self-Check

Reproduce the `statcheck` workflow (Michele Nuijten & Sacha Epskamp) to scan manuscript text or PDFs for APA-style null-hypothesis significance test (NHST) results (`t`, `F`, `r`, `z`, `chi2`) and verify that reported *p*-values match the reported test statistics and degrees of freedom.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `scan` | Auto Script | Parses APA-style `t`, `F`, `r`, `z`, and `χ²` statements, recomputes exact two-tailed and one-tailed *p*-values accounting for statistic rounding, and flags inconsistencies and `p = 0.05` decision errors | `.txt`, `.md`, `.tex`, or `.pdf` | `python3 scripts/check.py scan manuscript.pdf` |

## Workflow

1. Run offline on your draft text, LaTeX source, or compiled PDF:
   ```bash
   python3 scripts/check.py scan paper.txt
   python3 scripts/check.py scan paper.pdf --json
   ```
2. Review every flagged test against your Methods section:
   - Check if the test is **one-tailed** (flagged items explicitly note whether the one-tailed *p*-value matches).
   - Check if a **multiple-comparison correction** (Bonferroni, Holm, FDR) or robust/adjusted degrees of freedom (Welch, Greenhouse-Geisser) was applied.
   - Missing detections mean the formatting was non-APA (not a guarantee of zero errors).

See [sources.md](sources.md) for primary references and reproduction scope.

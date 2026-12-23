# Sources & Reproduction Scope · Problematic Paper Screener (PPS) & Crossref

## Primary Institutional Sources

- **Problematic Paper Screener (PPS)**: G. Cabanac, C. Labbé, & A. Magazinov (2021). *Tortured phrases: A dubious writing style emerging in science*. <https://arxiv.org/abs/2107.06751> and <https://arxiv.org/abs/2210.04895>
- **Crossref Reference Matching & Crossmark**: <https://www.crossref.org/documentation/retrieve-metadata/simple-text-query> and <https://www.crossref.org/services/crossmark/>
- **Crossref / Retraction Watch Data**: <https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/>
- **Crossref Similarity Check Guidance**: <https://www.crossref.org/documentation/similarity-check/similarity-report-understand/>
- **SciCiteVal (Claim-Citation Alignment)**: <https://aclanthology.org/2026.lrec-1.125/>
- **Figure & Table Cross-Reference Audit**: <https://github.com/scdenney/open-science-skills/blob/main/plugin/skills/figure-table-audit/SKILL.md>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `tortured-phrases` | Curated offline subset | Scans against a curated high-precision set of published PPS tortured phrases (case-insensitive word-boundary match). Covers classic CS/ML, stats, and biomedical substitutions; does not include PPS's full live multi-thousand phrase index. |
| `ref-audit` | Exact for LaTeX `\label`/`\ref`, heuristic for PDF/Markdown | Flags dangling references and unreferenced figures/tables; supplementary numbering spaces (`S1`, `A1`) are handled separately when prefixed. |
| `doi-check` | Live Crossref REST API (`--online` opt-in) | Sends only extracted public DOI strings to `api.crossref.org/works/<doi>` and inspects `update-to` / `updated-by` Crossmark notices. Offline by default (refuses network calls without `--online`). |

## Benign Explanations & False-Positive Boundaries

- **Tortured phrases**: Multilingual translation artifacts, domain homonyms, or literal quotes discussing the phenomenon itself.
- **Cross-reference audit**: Merged ranges (`Figures 2–4`), supplementary figures numbered independently, or scanned PDFs with incomplete OCR.
- **Crossref status**: Metadata lags publisher pages; errata may be minor typos unrelated to the cited result.

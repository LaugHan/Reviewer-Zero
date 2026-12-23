---
name: pps-crossref
description: Reproduces text, citation, and cross-reference checks from the Problematic Paper Screener (PPS), Crossref / Retraction Watch, and open-science-skills figure-table-audit: tortured-phrase scanning, figure/table cross-reference coverage, and opt-in online DOI/retraction verification.
---

# Problematic Paper Screener (PPS) & Crossref · Text & Citation Self-Check

Reproduce the text-terminology and citation-status checks established by the **Problematic Paper Screener (PPS)** (Cabanac, Labbé, Magazinov), **Crossref / Crossmark / Retraction Watch**, and open-science figure/table cross-reference audits.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `tortured-phrases` | Auto Script (Offline) | Scans text/LaTeX/PDF for known PPS "tortured phrases" (anomalous automated synonym substitutions) | `.txt`, `.md`, `.tex`, `.pdf` | `python3 scripts/check.py tortured-phrases paper.pdf` |
| `ref-audit` | Auto Script (Offline) | Audits figure/table labels vs. in-text references to flag dangling references and unreferenced orphan figures/tables | `.tex`, `.md`, `.txt`, `.pdf` | `python3 scripts/check.py ref-audit paper.tex` |
| `doi-check` | Auto Script (`--online` opt-in) | Extracts public DOIs and queries Crossref REST API (sending ONLY public DOIs, never draft text) to flag unresolved DOIs or Crossmark retraction/correction notices | `.bib`, `.txt`, `.pdf` | `python3 scripts/check.py doi-check refs.bib --online` |
| Claim-to-evidence audit | Agent-Assisted | Splits abstract/main claims into object, direction, condition, and magnitude and verifies support against figures/citations (SciCiteVal / NeurIPS #1) | PDF + cited papers | Manual / Agent review |

## Workflow

1. Run offline checks first (no network traffic):
   ```bash
   python3 scripts/check.py tortured-phrases manuscript.pdf
   python3 scripts/check.py ref-audit manuscript.tex
   ```
2. Only if you want to check whether cited DOIs have been retracted or updated, explicitly pass `--online`:
   ```bash
   python3 scripts/check.py doi-check refs.bib --online
   ```
   Only public DOI identifiers leave your machine; unpublished manuscript prose is never transmitted.
3. Review findings neutrally:
   - Non-native translation phrasing can trigger a tortured-phrase match; fix unclear terminology without inferring tool use or intent.
   - An erratum/correction on a cited work may only fix a funding grant number; open the publisher notice before deciding whether your citation is affected.

See [sources.md](sources.md) for primary references and reproduction scope.

---
name: paper-self-check
description: Master orchestrator skill for Reviewer-Zero. Routes a manuscript directory (PDF, CSV/XLSX tables, figures, LaTeX/BibTeX) through standalone institutional forensic skills (ETH Zurich SRI Lab, Data Colada, scrutiny/GRIM, statcheck, Elisabeth Bik/ORI, BMJ INSPECT-SR, PPS/Crossref) and produces a neutral pre-submission report.
---

# Reviewer-Zero · Master Paper Self-Check Skill

Run publicly documented forensic checks from established research-integrity institutions on your own manuscript before submission or during post-publication verification.

## Institutional Skill Packs

Each pack under `skills/<institution>/` reproduces that institution's published workflow and can be run standalone or together via this orchestrator:

| Institution Pack | Focus | Primary Disciplines | Key Automated Checks |
|---|---|---|---|
| [eth-sri](../eth-sri/SKILL.md) | ETH Zurich SRI Lab (ICLR 2027) | ML / CS / General | Multi-PRNG curve scan, table mean/range check, affine curve scaling, baseline table diff |
| [data-colada](../data-colada/SKILL.md) | Data Colada & Spreadsheet Forensics | All (CSV / XLSX) | XLSX formula-break & type-coercion audit, constant-offset runs, terminal-digit shifts, duplicate clustering |
| [scrutiny-grim](../scrutiny-grim/SKILL.md) | Brown & Heathers / Allard / Jung (`scrutiny`) | Psych / Social / Clinical / ML | Exact GRIM, GRIMMER, and DEBIT granularity tests |
| [statcheck](../statcheck/SKILL.md) | Nuijten & Epskamp (`statcheck`) | Psych / Biomed / Social | APA-style `t`, `F`, `r`, `z`, `χ²` *p*-value recomputation & decision-error flagging |
| [bik-ori](../bik-ori/SKILL.md) | Elisabeth Bik / ORI / EMBO / QUAREP-LiMi | Biomed / Natural Sciences | 8-orientation exact pixel match, perceptual dHash near-duplicate screening, non-destructive contrast enhancement |
| [inspect-sr](../inspect-sr/SKILL.md) | BMJ / Cochrane INSPECT-SR & IPD Tool | Clinical / Empirical / ML | Participant-flow conservation, row constraint/date rules, Wald-Wolfowitz runs test, governance & leakage checklist |
| [pps-crossref](../pps-crossref/SKILL.md) | Problematic Paper Screener & Crossref | All | Curated tortured-phrase scan, figure/table cross-reference audit, opt-in `--online` DOI/retraction check |

## Workflow

1. **Run the unified offline scanner first** from the repository root:
   ```bash
   python3 skills/paper-self-check/scripts/scan.py path/to/paper_folder
   ```
   Pass `--json` for structured output. Network calls are disabled by default; pass `--online` only if you want to query Crossref with extracted public DOIs (unpublished manuscript prose is never transmitted).
2. **Run targeted institutional skills for discipline-specific checks** that require semantic inputs (such as `(n, mean, sd)` columns for `scrutiny-grim`, baseline source tables for `eth-sri`, or eligibility rules for `inspect-sr`).
3. **Perform agent-assisted semantic verification** on flagged items and non-automatable checks (e.g., matching abstract claims against figures, checking train/test leakage in code, confirming shared controls in captions).
4. **Emit the standardized report**: Format your final output strictly according to [REPORT_TEMPLATE.md](../../REPORT_TEMPLATE.md) so every audit has the exact same 6-section layout (Metadata, Executive Summary, Institutional Method Coverage, `[F-xx]` Flagged Observations, Agent/Manual Notes, and Reproducibility Statement).

## Neutrality & Privacy Rules

- **Read-only & offline by default**: Never modify original manuscript files or upload unpublished text/raw data to external services.
- **No guilt inference**: Report only verifiable discrepancies, exact locations, recomputed values, and benign explanations. Never output a "fraud probability" or speculate on author intent.
- **Explicit coverage**: Always state which institutional checks ran, which flagged items, and which were skipped due to missing raw materials (such as uncropped images or raw training logs).

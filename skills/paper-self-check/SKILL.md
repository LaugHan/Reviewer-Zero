---
name: paper-self-check
description: Audit a manuscript, figure, table, or experimental claim before submission or after publication. Trace claims to evidence, investigate numerical or visual discrepancies with reproducible local checks, and report which conclusions the available records support.
---

# Reviewer-Zero · Paper Self-Check

Identify which conclusions depend on the evidence under review. A useful finding tells the reader what can be reproduced, which explanation the evidence rules out, and what remains uncertain.

## Workflow

Inventory the supplied files, manuscript version, discipline, and missing source records. Before reading the manuscript, run the offline scanner from the repository root.

```bash
python3 skills/paper-self-check/scripts/scan.py <target_path> --json
```

Check what the scanner actually examined. A skipped check, a failed extraction, and a completed search with no matches have different meanings. Use the relevant [institutional packs](#institutional-skill-packs) for checks that need a page, column, comparison source, or other context. Check the extracted values against the source before interpreting a match.

## Investigate the claim

Respect the requested scope. For a full paper, start with the main claims and locate the experiment, comparison, or measurement each depends on. Give priority to claims supported by a single result or sensitive to a small change in the reported values. Examine that evidence even when no script flags it.

**Derive a test from the paper.** What relationship should hold if the reported procedure produced these observations? Check the caption, units, grouping, precision, and processing order. Distinguish what the authors state from what you infer about a plot. If a discrepancy appears, identify plausible explanations and choose a calculation whose outcome would distinguish them. Check each flag against available source records and the relevant pack's benign explanations.

**Follow the evidence beyond the bundled commands.** When a script cannot answer the question, write and run a small offline analysis in a temporary directory. Keep inputs unchanged. Test the proposed explanation on the recovered values. A negative result excludes only the specific model and range tested. If the discrepancy persists, use its structure to decide what to try next.

**Trace the source.** Distinguish quoted benchmarks from results the paper says it measured. Start with supplied references. If the user authorizes literature retrieval, follow public citations to the original papers and supplements. Use public bibliographic identifiers only. Record the version, table or figure, units, and alignment rule. Check whether a shared benchmark or an earlier source explains the overlap. If several papers report the same values, leave the direction of reuse open.

**Test a prediction.** When fitting an explanation, reserve other observations, curves, or panels where possible. Fix the rule before predicting them. Compare errors at the precision of the source and against a suitable control. Record the search range, fitted parameters, and exceptions. Label a fit to the discovery data as exploratory when independent validation is unavailable.

**Assess the consequence.** Recompute the comparison after correcting or setting aside the affected evidence. Identify which claims still have independent support. A figure, table, and paragraph derived from the same runs count as one source. Stop when the discrepancy is explained, its impact is established, or further progress depends on a specific missing record. Name that record and the question it would settle.

## Report

Use all six sections of [REPORT_TEMPLATE.md](../../REPORT_TEMPLATE.md). Separate institutional check results from custom analyses in the agent notes. Give enough detail to reproduce each material finding, including the location, calculation or command, observed and expected values, and remaining explanations. Mark unverified areas as `Not Assessed`. Keep conclusions specific to the evidence examined.

## Institutional Skill Packs

Choose a pack based on the evidence available. Check its reproduction scope before interpreting the result.

| Institution Pack | Focus | Primary Disciplines | Key Automated Checks |
|---|---|---|---|
| [eth-sri](../eth-sri/SKILL.md) | ETH Zurich SRI Lab (ICLR 2027) | ML / CS / General | Multi-PRNG curve scan, table mean/range check, affine curve scaling, baseline table diff |
| [data-colada](../data-colada/SKILL.md) | Data Colada & Spreadsheet Forensics | All (CSV / XLSX) | XLSX formula-break & type-coercion audit, constant-offset runs, terminal-digit shifts, duplicate clustering |
| [scrutiny-grim](../scrutiny-grim/SKILL.md) | Brown & Heathers / Allard / Jung (`scrutiny`) | Psych / Social / Clinical / ML | Exact GRIM, GRIMMER, and DEBIT granularity tests |
| [statcheck](../statcheck/SKILL.md) | Nuijten & Epskamp (`statcheck`) | Psych / Biomed / Social | APA-style `t`, `F`, `r`, `z`, `χ²` *p*-value recomputation & decision-error flagging |
| [bik-ori](../bik-ori/SKILL.md) | Elisabeth Bik / ORI / EMBO / QUAREP-LiMi | Biomed / Natural Sciences | 8-orientation exact pixel match, perceptual dHash near-duplicate screening, non-destructive contrast enhancement |
| [inspect-sr](../inspect-sr/SKILL.md) | BMJ / Cochrane INSPECT-SR & IPD Tool | Clinical / Empirical / ML | Participant-flow conservation, row constraint/date rules, Wald-Wolfowitz runs test, governance & leakage checklist |
| [pps-crossref](../pps-crossref/SKILL.md) | Problematic Paper Screener & Crossref | All | Curated tortured-phrase scan, figure/table cross-reference audit, opt-in `--online` DOI/retraction check |

## Neutrality & Privacy Rules

- **Read-only & offline by default**: Never modify original manuscript files or upload unpublished text/raw data to external services. Use `--online` only with explicit permission for public DOI lookups. Omit personal paths and identifiers from reports.
- **No guilt inference**: Report only verifiable discrepancies, exact locations, recomputed values, and benign explanations. Never output a "fraud probability" or speculate on author intent.
- **Explicit coverage**: Always state which institutional checks ran, which flagged items, and which were skipped due to missing raw materials (such as uncropped images or raw training logs).

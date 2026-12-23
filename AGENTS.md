# AGENTS.md

Operational manual for AI coding agents using or contributing to **Reviewer-Zero**.
Determine first whether the user is **auditing a paper (Mode A)** or **contributing to this repository (Mode B)**, and follow the corresponding workflow strictly.

---

## 0. Core Architecture & Non-Negotiable Guardrails

Reviewer-Zero packages publicly documented forensic workflows from established research-integrity groups into minimal, standalone, reusable English **Skills**:

```text
METHODS.md                       # Master index of institutional Skill packs + artifact cross-index
REPORT_TEMPLATE.md               # Mandatory unified output format for every paper audit
CONTRIBUTING.md                  # Human contributor guide (methods, code, verified cases)
skills/
├── paper-self-check/            # Master orchestrator Skill + unified offline scanner (scripts/scan.py)
├── eth-sri/                     # ETH Zurich SRI Lab (ICLR 2027: multi-PRNG, table mean, curve scale, baseline diff)
├── data-colada/                 # Data Colada (XLSX formula/type audit, constant-offset runs, terminal digits, clustering)
├── scrutiny-grim/               # Brown & Heathers / Allard / Jung (exact GRIM, GRIMMER, DEBIT)
├── statcheck/                   # Nuijten & Epskamp (APA t/F/r/z/chi2 p-value recomputation)
├── bik-ori/                     # Elisabeth Bik / ORI / EMBO (8-way exact & dHash near-dup, contrast enhance)
├── inspect-sr/                  # BMJ / Cochrane INSPECT-SR & IPD (flow conservation, constraints, runs test, governance)
└── pps-crossref/                # Problematic Paper Screener & Crossref (tortured phrases, ref audit, opt-in DOI check)
tests/test_paper_self_check.py   # Automated unit + catalogue + template integrity tests
```

### Non-Negotiable Guardrails (Apply to Both Modes)

1. **Strict neutrality**: Report only verifiable observations, recomputed values, exact locations, and benign explanations. **Never** assign a "fraud score", "misconduct probability", or speculate on author intent.
2. **Read-only & offline by default**: Never modify original manuscript files or upload unpublished text/data to external APIs. Online metadata queries (`doi-check --online`) require explicit user opt-in and transmit only public DOI strings.
3. **Zero PII or identifier leakage**: Never echo participant IDs, raw invalid cell text, unpublished drafts, or local personal paths in outputs, errors, or commits. Identify records by file/page/row/cell index only.
4. **Language boundary**: Keep `README.md` in English as the default landing page, with `README_zh.md` and `CHECKLIST.md` in Chinese. Write all methods (`METHODS.md`), skills (`skills/`), scripts, report templates, contribution docs, tests, and `AGENTS.md` in **English**.

---

## Mode A · Auditing a Paper (User Workflow)

When a user asks you to check their own manuscript or verify a published paper using Reviewer-Zero, execute these **5 mandatory steps in order**:

### Step 1 — Inventory Materials & Declare Gaps
- Inspect the user's target path (PDF, CSV, XLSX, images, `.tex`, `.bib`, code/logs). Never modify source files.
- Identify the paper's discipline (`ML/CS`, `Biomed/Clinical`, `Social/Psych`, or `General`) and explicitly note which raw materials are **missing** (e.g., no raw training logs, no uncropped blots, no source spreadsheets).

### Step 2 — Run the Unified Offline Scanner First (Mandatory)
- Always run the deterministic scanner before doing any manual/LLM reading:
  ```bash
  python3 skills/paper-self-check/scripts/scan.py <target_path> --json
  ```
- Only add `--online` if the user explicitly asks to verify public DOIs against Crossref.

### Step 3 — Run Targeted Institutional Skills
Based on discipline and available files, read the relevant `skills/<institution>/SKILL.md` and run parameterized checks that `scan.py` cannot guess automatically:
- **ML / CS papers**: `eth-sri` (`prng-scan --pdf --page N`, `table-mean`, `baseline-diff`), `pps-crossref` (`tortured-phrases`, `ref-audit`), `inspect-sr` (ML train/test leakage & baseline fairness checklist).
- **Biomed / Clinical papers**: `bik-ori` (`exact-dups`, `near-dups`, `contrast-enhance` into a separate preview folder), `data-colada` (`xlsx-audit`, `offset-runs`), `inspect-sr` (`flow-check`, `constraint-check`, `runs-test`, ethics/protocol checklist).
- **Psychology / Social Science / Empirical papers**: `scrutiny-grim` (`grim`, `grimmer`, `debit` preserving trailing zeros), `statcheck` (`scan`), `data-colada` (`terminal-digits`, `value-clustering`).

### Step 4 — Agent-Assisted Semantic Verification (Evidence-Bound Only)
- For every flagged item, cross-check against raw logs, captions, Methods text, and `skills/<institution>/sources.md` benign explanations.
- Perform applicable non-scriptable checks (abstract claim vs. figure/table support, train/test data leakage in code, shared-control disclosure, scale/color-bar calibration) and mark unverified areas explicitly as `Not Assessed`.

### Step 5 — Emit the Standardized Report (Mandatory Format)
- Present the final audit strictly following **`REPORT_TEMPLATE.md`** (all 6 sections: Audit Metadata, Executive Summary, Institutional Method Coverage, Flagged Observations `[F-01]` cards, Agent & Manual Verification Notes, and Reproducibility & Privacy Statement).
- Do not invent an ad-hoc summary format; every user running Reviewer-Zero must get the same uniform, comparable report structure.

---

## Mode B · Contributing to Reviewer-Zero (Builder Workflow)

Read `CONTRIBUTING.md` and `METHODS.md` before creating or modifying repository files.

### 1. Adding or Extending an Institutional Skill Pack
Methods are organized **by institution or published open-science tool** under `skills/<institution>/`.
- Check `METHODS.md` first: if the institution already exists under `skills/`, extend it rather than creating a duplicate directory.
- Every standalone pack `skills/<institution>/` must contain:
  - `SKILL.md`: YAML frontmatter (`name`, `description`), Checks table (`Check | Mode | What It Tests | Inputs | Command`), workflow, neutrality rules.
  - `sources.md`: Primary public `https://` URLs, `## Reproduction Scope` (explicitly distinguishing exact reproductions vs. clean-room approximations), and `## Benign Explanations`.
  - `scripts/check.py`: Python 3.9+, stdlib-first (graceful error if optional `numpy`/`PIL`/`pypdf` missing), `--json` flag on every subcommand, read-only, offline by default, never echoing sensitive IDs.
  - `assets/` (optional): **synthetic** fixture data only.
- Distill **all core variants** the institution publicly documented (e.g., multiple PRNG families + control seeds) so running the Skill reproduces that institution's workflow faithfully.
- Wire updates into:
  1. `METHODS.md` (Institutional Skill Packs table + Artifact Cross-Index).
  2. `skills/paper-self-check/scripts/scan.py` and `skills/paper-self-check/SKILL.md` (for zero-arg offline checks).
  3. `tests/test_paper_self_check.py` (synthetic-data unit tests + catalogue checks).

### 2. Submitting a Verified Case or Error Example
- **Public cases only**: Place under `cases/` with exact paper version links, linked institutional Skill pack, reproducible commands/values, **author response or correction links**, and an explicit **as-of date**.
- **Unpublished / private errors**: Never commit identifiable draft details; convert the failure mode into an anonymized **synthetic test fixture** under `tests/` or `skills/<institution>/assets/`.

### 3. Mandatory Verification Gate
Before committing or opening a PR, run the full test suite from the repository root and confirm all tests pass:

```bash
python3 -m unittest discover -s tests -v
```

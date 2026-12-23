# AGENTS.md

Instructions for AI coding agents contributing to **Reviewer-Zero**.
**Read `CONTRIBUTING.md` and `METHODS.md` before creating or modifying any files.**

## 1. Mission & Non-Negotiable Guardrails

Reviewer-Zero distills publicly documented forensic methods from established research-integrity groups into minimal, reproducible self-check Skills so authors can audit their own manuscripts proactively.

- **Strict neutrality**: State only verifiable observations, recomputed values, and published sources. Never infer author intent, output a "fraud probability", or target individuals.
- **Read-only & offline by default**: Scripts must never modify input files or send manuscript prose/raw data over the network. Any online metadata lookup (e.g., Crossref DOIs) must require an explicit `--online` flag and transmit only public identifiers.
- **Zero private data or PII**: Never add unpublished manuscripts, private correspondence, real participant IDs, or personal local paths. Scripts must never echo record IDs or raw invalid cell values in stdout/stderr; identify rows/columns/cells by index only.
- **Language boundary**: Keep `README.md` (and `CHECKLIST.md`) in Chinese. Write all methods (`METHODS.md`), skills (`skills/`), scripts, tests, contribution docs, and templates in **English**.

## 2. How to Contribute a Method (Institutional Skill Pack)

Methods are organized **by institution or published open-science tool** under `skills/<institution>/` (not by ad-hoc topic lists).

1. Check `METHODS.md` first. If the institution already has a pack under `skills/`, extend that pack instead of creating a duplicate directory.
2. Every standalone pack `skills/<institution>/` must follow this exact structure:
   ```text
   skills/<institution>/
   ├── SKILL.md           # Frontmatter (name, description), Checks table, commands, neutrality rules
   ├── sources.md         # Public https:// URLs, "## Reproduction Scope", "## Benign Explanations"
   ├── scripts/check.py   # Python 3.9+, stdlib-first, --json flag, read-only, offline by default
   └── assets/            # Optional synthetic test fixtures ONLY
   ```
3. **High-fidelity & honest scope**: Cover all core variants/generators the institution publicly documented (e.g., multiple PRNG families and control seeds). In `sources.md`, explicitly state what is an **exact reproduction** vs. a **clean-room approximation** from a public blog or paper.
4. **Update indexes & orchestrator**:
   - Register the pack in `METHODS.md` (both the Institutional Skill Packs table and the Cross-Index by Artifact Type).
   - If the pack has zero-argument offline checks, wire them into `skills/paper-self-check/scripts/scan.py` and list the pack in `skills/paper-self-check/SKILL.md`.
5. **Add synthetic unit tests** under `tests/test_paper_self_check.py`.

## 3. How to Contribute a Verified Case or Error Example

- **Public cases only**: Place under `cases/` and include exact paper version links (arXiv/DOI/OpenReview), linked institutional Skill pack, reproducible commands/values, **author response or correction links**, and an explicit **as-of date**.
- **Unpublished or private errors**: Do **not** include identifiable manuscript details. Convert the issue into an anonymized **synthetic test fixture** under the relevant skill pack or `tests/`.

## 4. Mandatory Verification Before Finishing

Run the full test suite from the repository root and confirm all tests pass with zero tracebacks:

```bash
python3 -m unittest discover -s tests
```

Verify your diff contains no private data, local paths, or unverified claims before opening a PR or committing.

# Contributing to Reviewer-Zero

Reviewer-Zero exists to make **publicly documented academic forensic methods** transparent, reproducible, and accessible so every author can self-check their work before or after publication.

All technical documentation, skills, scripts, and tests are maintained in **English**.

---

## Choose Your Contribution Track

| What You Want to Contribute | Where to Start | Required Evidence |
|---|---|---|
| **1. Add a New Institutional Skill Pack** (distill a known lab/group/tool's published detection workflow) | [Submit a Method Issue](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-method.yml) or open a PR | Public primary source (paper, lab blog, or open-source repo) + exact reproduction scope |
| **2. Improve an Existing Skill Pack** (add a sub-check, PRNG family, parser, or unit test) | Open a PR modifying `skills/<institution>/` | Link to the institution's documented rule + synthetic-data unit test |
| **3. Submit a Verified Case or Error Report** (document an error caught by a reproducible method) | [Submit a Case Issue](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-case.yml) or open a PR | Public paper/notice links, linked skill pack, reproducible steps, and author response/status |

---

## Track 1: Distilling an Institution's Method into a Reusable Skill

Before adding a new pack, check [METHODS.md](METHODS.md). If the check belongs to an institution already listed under `skills/`, extend that pack instead of creating a duplicate directory.

Every standalone pack under `skills/<institution>/` must contain:

```text
skills/<institution>/
├── SKILL.md           # Concise English workflow: checks table, commands, neutrality rules
├── sources.md         # Primary institutional URLs, Reproduction Scope table, benign explanations
├── scripts/check.py   # Minimal, read-only, offline-by-default CLI supporting --json (if automatable)
└── assets/            # Optional synthetic fixture data only (never real unpublished data)
```

### Mandatory Engineering & Neutrality Standards

1. **Faithful & honest scope**: Reproduce the exact procedure the institution publicly documented (e.g., all PRNG families or statistical distributions they test). In `sources.md`, explicitly state what is an **exact reproduction** vs. a **clean-room approximation** from a blog/paper.
2. **Offline & read-only by default**: Never modify input files. Never upload manuscript prose or raw data to third-party APIs. Any metadata lookup (e.g., Crossref DOIs) must require an explicit `--online` flag and transmit only public identifiers.
3. **No PII or identifier leakage**: Never echo participant IDs or raw invalid cell text in CLI output or error messages; reference rows/columns/cells by index.
4. **Always include benign explanations**: Every check output and `sources.md` must document common harmless causes (false-positive boundaries) and concrete verification steps.
5. **Synthetic unit tests**: Add tests under `tests/` using synthetic fixtures and run:
   ```bash
   python3 -m unittest discover -s tests
   ```

---

## Track 3: Submitting a Verified Case or Error Report

To keep Reviewer-Zero strictly objective, neutral, and non-targeted:

- **Public cases only**: Include public links to the exact manuscript version (arXiv/DOI/OpenReview), figure/table number, linked institutional Skill pack (e.g., `eth-sri`), reproducible verification steps, **author response or correction links**, and publication status with an explicit **as-of date**.
- **Unpublished / personal errors**: If you discovered an issue in your own unpublished draft or private dataset, **do not** share identifiable manuscript text or author details. Instead, submit an anonymized **synthetic test fixture** demonstrating the failure mode so the checker can catch it for others.
- **Strict neutrality**: State only verifiable observations and recomputed values. Never speculate about intent, assign a "fraud score", or target individuals.

---

## Before Opening a Pull Request

- Update [METHODS.md](METHODS.md) if adding a new institutional Skill pack or sub-check.
- Verify all automated checks and catalogue integrity tests pass:
  ```bash
  python3 -m unittest discover -s tests
  ```
- Confirm no private drafts, personal data, or local absolute paths appear in diffs.

[Back to Methods Index](METHODS.md) · [Back to README](README.md) · [中文说明](README_zh.md)

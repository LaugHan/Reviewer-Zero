## Summary

- **Contribution track**: [ ] New Institutional Skill Pack / [ ] Existing Skill Improvement / [ ] Verified Public Case / [ ] Docs or Tests
- **Linked institutional pack**: `skills/...`
- **Primary public source(s)**:

## Pre-Merge Checklist

- [ ] Methods, skills, scripts, and tests are written in English (`README_zh.md` and `CHECKLIST.md` remain Chinese).
- [ ] `sources.md` lists primary public URLs, exact **Reproduction Scope**, and **Benign Explanations**.
- [ ] Scripts are read-only, offline by default (any network lookup requires `--online` and sends only public identifiers), and do not echo sensitive IDs.
- [ ] Only synthetic fixtures or public references are included (no unpublished drafts or private data).
- [ ] `METHODS.md` is updated to reflect any new skill pack or sub-check.
- [ ] All unit and catalogue integrity tests pass (`python3 -m unittest discover -s tests`).

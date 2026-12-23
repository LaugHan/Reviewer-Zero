---
name: bik-ori
description: Reproduces published image-integrity screening workflows from Elisabeth Bik, ORI Forensic Tools, EMBO Data Integrity, and QUAREP-LiMi: exact dihedral duplication, perceptual dHash near-duplicate screening, and non-destructive contrast enhancement for splice/background inspection.
---

# Elisabeth Bik / ORI / EMBO · Image Integrity Self-Check

Reproduce the visual-screening and copy-move preparation steps documented by Elisabeth Bik (*Science Integrity Digest*), the U.S. Office of Research Integrity (ORI) Forensic Tools, EMBO Data Integrity, and QUAREP-LiMi on your own figure panels before submission.

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `exact-dups` | Auto Script | Tests pairs or a folder of single-panel images for exact pixel equality across all 8 rotations/flips | 2 images or image folder | `python3 scripts/check.py exact-dups figures/` |
| `near-dups` | Auto Script | Computes 64-bit difference hashes (dHash) across all 8 orientations to rank near-duplicate / recompressed candidates for visual review | Image folder | `python3 scripts/check.py near-dups figures/ --max-distance 6` |
| `contrast-enhance` | Auto Script | Generates read-only contrast-stretched and gamma-boosted copies into an output directory to expose splice boundaries or flat backgrounds | Image + output dir | `python3 scripts/check.py contrast-enhance blot.png out_preview/` |
| Scale bar, color bar & channel audit | Manual / Agent | Verifies scale bars against pixel calibration, checks color-scale multipliers across panels, and verifies channel/overlay alignment against raw acquisitions | Raw originals + captions | Manual / Agent review |

## Workflow

1. Run offline on single-panel copies (requires `Pillow >= 9.1`; originals are never modified):
   ```bash
   python3 scripts/check.py exact-dups panel_a.png panel_b.png
   python3 scripts/check.py near-dups panels_dir/ --max-distance 6
   python3 scripts/check.py contrast-enhance blot.png preview_dir/
   ```
   Add `--json` for structured output.
2. Interpret flags carefully:
   - Similarity scores (`near-dups`) only prioritize human inspection; they do **not** prove inappropriate duplication.
   - Shared control panels, multi-channel captures of the same field of view, or regular microscopy arrays legitimately produce high similarity. Verify against uncropped originals, sample IDs, and figure captions.
   - Always check color-bar multipliers across compared panels before comparing signal intensity by color alone (QUAREP-LiMi).

See [sources.md](sources.md) for primary sources and reproduction scope.

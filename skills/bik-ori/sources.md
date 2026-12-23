# Sources & Reproduction Scope · Elisabeth Bik / ORI / EMBO / QUAREP-LiMi

## Primary Institutional Sources

- **Elisabeth Bik (*Science Integrity Digest*, 2019)**: *Scanning for duplications* (Categories I, II, III image duplications). <https://scienceintegritydigest.com/2019/11/23/scanning-for-duplications/>
- **U.S. Office of Research Integrity (ORI)**: *Forensic Tools* (contrast/gradient/overlay inspection actions). <https://ori.hhs.gov/forensic-tools>
- **EMBO Data Integrity**: *The Data Detective* (uncropped blots, splice seams, background continuity). <https://www.embo.org/people/the-data-detective/>
- **PLOS ONE Figure Guidelines**: <https://journals.plos.org/plosone/s/figures>
- **Rossner & Yamada (*Journal of Cell Biology*, 2004)**: *What's in a picture? The temptation of image manipulation*. <https://pmc.ncbi.nlm.nih.gov/articles/PMC2172141/>
- **QUAREP-LiMi (Nature Methods, 2023)**: Microscopy scale-bar and color-scale reporting checklist. <https://www.nature.com/articles/s41592-023-01987-9>
- **Open-source copy-move reference implementation**: <https://github.com/researchintegrity/copy-move-detection>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `exact-dups` | Exact RGBA comparison | Checks all 8 dihedral transformations (rotations & flips) on single-frame 8-bit images after EXIF orientation normalization. Does not detect partial crops, rescaling, or lossy recompression. |
| `near-dups` | Lightweight perceptual screening (dHash) | Screens whole-panel near-duplicates across all 8 orientations to prioritize manual inspection. Does **not** replace sub-region SIFT/ORB copy-move detectors for cropped overlaps inside a single panel. |
| `contrast-enhance` | Faithful non-destructive preview | Writes auto-contrast and gamma-boosted copies into a separate output directory so authors can inspect gel/blot splice boundaries without altering source files. |

## Benign Explanations & False-Positive Boundaries

- **Shared controls**: Reusing a control panel across sub-experiments is valid when explicitly disclosed in the figure caption.
- **Multi-channel imaging**: Brightfield/fluorescence channels of the same specimen share identical background or contour geometry.
- **JPEG artifacts**: Compression blocks can create rectangular edges under strong contrast enhancement; always verify against lossless/uncropped raw captures.

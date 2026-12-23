# When Privacy Hurts Mergeability: eight scores differ by exactly 20 points

[When Privacy Hurts Mergeability, Table 10](https://arxiv.org/pdf/2608.26655v1#page=16) reports private ViT-B/16 results. Each Weight Averaging score is exactly 20 percentage points below the corresponding non-private ViT-B/32 score in [AdaMerging, Table 1](https://arxiv.org/pdf/2310.02575v2#page=7), reference 38 of the preprint.

| Weight Averaging (%) | SUN397 | Cars | RESISC45 | EuroSAT | SVHN | GTSRB | MNIST | DTD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AdaMerging | 65.3 | 63.4 | 71.4 | 71.7 | 64.2 | 52.8 | 87.5 | 50.1 |
| DP + Weight Averaging | 45.3 | 43.4 | 51.4 | 51.7 | 44.2 | 32.8 | 67.5 | 30.1 |

## Does the pattern extend to language tasks?

[Table 11](https://arxiv.org/pdf/2608.26655v1#page=18) reports RoBERTa-Base scores on GLUE. Match methods by name and keep the eight columns in printed order. The tasks differ across domains, so this comparison tests the arrangement of digits only. Exclude the average column.

| Method | Same tenths digit | Same score |
|---|---:|---:|
| Weight Averaging | 8/8 | 0/8 |
| RegMean | 8/8 | 3/8 |
| Task Arithmetic | 8/8 | 5/8 |
| TIES-Merging | 8/8 | 3/8 |
| Four merging methods | **32/32** | **11/32** |
| Individual training | 7/8 | 2/8 |

[ETH Zurich SRI](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-NUkP7guv48) reported the four-method comparison for the preprint. Its ICLR submission counterpart has 31/32 matching tenths digits. The table above uses arXiv v1 throughout.

Including Individual training gives 39 matches in 40 positions. Apply the same column permutation to all five rows of the vision table and compare again. Of the 40,320 orders, only the printed order gives 39 matches. The next highest count is 33. This checks sensitivity to column order. It does not estimate the probability of misconduct.

## Reproduce the comparison

Use Python 3 and Poppler's `pdftotext` from the repository root. The [script](dp-merging/verify.py) reads the two local PDFs and compares scores in integer tenths.

```sh
curl -fsSL https://arxiv.org/pdf/2310.02575v2 -o ada-v2.pdf
curl -fsSL https://arxiv.org/pdf/2608.26655v1 -o dp-v1.pdf
python3 cases/dp-merging/verify.py ada-v2.pdf dp-v1.pdf
```

## What the comparison establishes

The reported advantage over these baselines depends on their provenance. Use the [ETH SRI skill](../skills/eth-sri/SKILL.md) to compare each baseline with its task-level evaluation export. Check the model, privacy budget and run identifiers, then recompute the margins. A table template with stale cells could also produce overlap. [PCB-Merging, Table 12](https://arxiv.org/pdf/2410.02396v1#page=21) contains four of the same vision rows, so the matches cannot identify a unique source or establish intent.

As of 2026-12-23, [arXiv lists v1](https://arxiv.org/abs/2608.26655) and SRI records [ICLR submission 39341](https://openreview.net/forum?id=NUkP7guv48) as rejected. SRI reports that the authors referred to unrounded means in their rebuttal. The comparison here concerns the eight printed task scores in each row.

# Sources & Reproduction Scope · Data Colada & Spreadsheet Forensics

## Primary Institutional Sources

- **Data Colada #109** (2023): Spreadsheet formula/sorting & `calcChain` inspection. <https://datacolada.org/109>
- **Data Colada #98** (2021): Terminal-digit & round-number (`00`/`000`) distribution shifts across waves. <https://datacolada.org/98>
- **Data Colada #77** (2019): Duplicate-value clustering and integer/decimal permutation reference. <https://datacolada.org/77>
- **Microsoft Open XML Documentation**: *Working with the calculation chain* (explicitly noting recalculation behavior). <https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/working-with-the-calculation-chain>
- **UK DESNZ Modelling QA Guidance (§3.3.7)**: Formula consistency along spreadsheet columns. <https://assets.publishing.service.gov.uk/media/692eb95bb3b9afff34e96353/desnz-qa-modelling-guidance.pdf>
- **Ziemann et al. (2016)**: Gene-name / identifier Excel date-coercion scan. <https://pmc.ncbi.nlm.nih.gov/articles/PMC4994289/>
- **Science Detective**: Copy-paste consecutive numerical runs. <https://www.sciencedetective.org/scientific-datasets-are-riddled-with-copy-paste-errors/>

## Reproduction Scope

| Component | Fidelity | Notes |
|---|---|---|
| `xlsx-audit` | Exact XML inspection (stdlib `zipfile` + `ElementTree`) | Normalizes relative row references per column to flag isolated constant overrides or formula-pattern breaks, inspects `xl/calcChain.xml` presence, and flags mixed date-serial / string columns and suspicious scientific-notation IDs. Does not evaluate arbitrary Excel macro/VBA code. |
| `offset-runs` | Exact `Decimal` arithmetic | Detects consecutive runs of identical `left - right` in file row order; blank rows break runs. |
| `terminal-digits` | Exact frequency summary | Reports shares ending in `0`, `00`, `000` and last-digit histogram across batches without assuming Benford's Law or uniform digits by default. |
| `value-clustering` | Faithful to Data Colada #77 | Computes mean duplicate count and runs a seeded permutation test shuffling fractional parts across rows when decimals exist and are exchangeable. |

## Benign Explanations & False-Positive Boundaries

- **Formula breaks**: Summary rows, piecewise thresholds, or header/footer notes inside a sheet column.
- **`calcChain.xml`**: Recalculating or re-saving a file in Excel or LibreOffice rewrites the calculation chain.
- **Constant offsets**: Shared reference subtraction, calibration shifts, or unit conversions.
- **Value clustering / terminal digits**: Sensor quantization, lower detection limits, discrete Likert items, or batch-level change in recording instrument.

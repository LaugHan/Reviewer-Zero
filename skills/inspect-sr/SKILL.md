---
name: inspect-sr
description: Reproduces study-trustworthiness checks from BMJ / Cochrane INSPECT-SR and the IPD Integrity Tool: participant-flow conservation, eligibility/date constraint validation, Wald-Wolfowitz runs test, plus structured design governance checks (ethics, pre-registration, throughput, randomization, unit of analysis, ML data leakage).
---

# BMJ / Cochrane INSPECT-SR & IPD Integrity Tool · Study Design Self-Check

Reproduce the study-trustworthiness and individual-participant-data (IPD) checks established by the international **INSPECT-SR** collaboration (published in *The BMJ*, endorsed by Cochrane) and the **IPD Integrity Tool** (*Research Synthesis Methods*), alongside ML experimental-design checks (NeurIPS Checklist, Kapoor & Narayanan leakage taxonomy).

## Checks Included

| Check | Mode | What It Tests | Inputs | Command |
|---|---|---|---|---|
| `flow-check` | Auto Script | Checks sample/participant flow conservation across stages (`enrolled -> allocated -> excluded/lost -> analyzed`) | JSON counts file | `python3 scripts/check.py flow-check flow.json` |
| `constraint-check` | Auto Script | Validates row-level CSV records against explicit eligibility/range/date rules (redacts IDs) | CSV + rules | `python3 scripts/check.py constraint-check ipd.csv --rule "age>=18" --rule "age<=65"` |
| `runs-test` | Auto Script | Wald-Wolfowitz runs test on an ordered binary sequence to flag unusual clustering or alternation | CSV | `python3 scripts/check.py runs-test ipd.csv group_binary` |
| Governance & protocol audit | Manual / Agent | Ethics approval dates & scope (2.1), pre-registered vs. reported outcomes (2.3 / COMPare), recruitment/compute throughput (2.4–2.5), randomization balance (4.2), unit of analysis / SuperPlots, ML train/test leakage & baseline fairness | Protocol, ethics docs, code, manuscript | Structured review below |

## Automated Script Usage

```bash
python3 scripts/check.py flow-check flow.json
python3 scripts/check.py constraint-check data.csv --rule "age>=18" --rule "age<=65" --date-order "start_date<=end_date"
python3 scripts/check.py runs-test data.csv arm
```
Add `--json` for structured output.

## Structured Manual / Agent Checks (INSPECT-SR & ML Design)

When auditing a full manuscript and study records, verify each applicable item and explicitly mark non-applicable items as `N/A`:
1. **Ethics & approval scope (INSPECT 2.1)**: Match approval ID, institution, approval date, and covered sites against recruitment start date.
2. **Pre-registration vs. final report (INSPECT 2.3 / COMPare)**: Compare original registered primary/secondary outcomes against reported ones in both directions; mark any undisclosed outcome switching.
3. **Time & throughput feasibility (INSPECT 2.4–2.5)**: Check enrolled participants per site per day (or GPU-hours vs. compute cluster availability).
4. **Randomization mechanism (INSPECT 4.2)**: Verify group-size balance against the stated block/stratified randomization scheme (do not assume all baseline *p*-values are independent uniform).
5. **Unit of analysis (SuperPlots / Lazic)**: Separate biological replicates from technical repeats (e.g., 35 fields of view from 3 experiments are not $n = 35$ independent experiments).
6. **ML information isolation & baseline fairness (Kapoor & Narayanan / NeurIPS)**: Check entity/time-level train-test leakage, preprocessing fit on test data, and matched compute/tuning budgets across baselines.

See [sources.md](sources.md) for primary citations and reproduction scope.

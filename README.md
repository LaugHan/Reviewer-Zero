![Reviewer-Zero](assets/reviewer-zero.svg)

## Reviewer-Zero: Spot Potential Issues Before They Do.

[![License: MIT](https://img.shields.io/github/license/PeerPatch/Reviewer-Zero)](LICENSE)

**English** | [中文](README_zh.md)

From the natural sciences to computer science, a wave of online scrutiny over research integrity is gaining momentum.<sup><a name="overview-sources" href="#references">[1–11]</a></sup>

<a name="cases"></a>

- **[Setting `np.random.default_rng` to seed 7 reconstructed 24 training curves point-by-point in an ICLR 2027 submission][sri]**<sup><a name="cite-sri" href="#ref-sri">11</a></sup><br>Researchers at ETH Zurich's SRI Lab initialized a random number generator with `np.random.default_rng(7)` and added the generated noise to trend functions to reconstruct [Figure 4(b) of the initial Agent-Reflex preprint](cases/agent-reflex.md)<sup><a name="cite-agent-figure" href="#ref-agent-figure">12</a></sup>. In a [correction draft][agent-draft]<sup><a name="cite-agent-draft" href="#ref-agent-draft">13</a></sup>, the authors explained that placeholder curves had been used by mistake when plotting. arXiv preprint <sub>[![Withdrawn](assets/preprint-withdrawn-en.svg)][agent-withdrawal]</sub><sup><a name="cite-agent-withdrawal" href="#ref-agent-withdrawal">14</a></sup><sub>![(as of 12/22/2026)](assets/as-of-2026-12-22-en.svg)</sub>.
- **[All eight scores in a model merging baseline differ by exactly 20 percentage points from an earlier table](cases/dp-merging.md)**. Compare the source PDFs and check which digits recur across vision and language tasks.
- **[Two columns in a *Nature* paper differed by an identical 0.30 percentage points across 35 consecutive rows][hdac6-report]**<sup><a name="cite-hdac6-report" href="#ref-hdac6-report">15</a></sup><br>In the [Figure 4c source data spreadsheet (XLSX)][hdac6-data]<sup><a name="cite-hdac6-data" href="#ref-hdac6-data">16</a></sup> of this DNA damage study, `D5:D39` and `E5:E39` record the percentage of γH2AX-positive cells in the shHDAC6 group at 0 h and 24 h. Subtracting row by row in the original table order yields a constant difference. Published in 2024, <sub>[![Retracted](assets/retracted-en.svg)][hdac6-retraction]</sub><sup><a name="cite-hdac6-retraction" href="#ref-hdac6-retraction">17</a></sup><sub>![(as of 12/22/2026)](assets/as-of-2026-12-22-en.svg)</sub>.
- **[In a *Nature Cell Biology* paper, bioluminescence mouse images from different experimental groups shared highly similar backgrounds][rab22a-report]**<sup><a name="cite-rab22a-report" href="#ref-rab22a-report">18</a></sup><br>In this osteosarcoma metastasis study, [the upper-right panel of Fig. 3f and the lower-left panel of Fig. 3i][rab22a-figure]<sup><a name="cite-rab22a-figure" href="#ref-rab22a-figure">19</a></sup> display similar mouse outlines and forelimb positions. Their color-scale multipliers are 10⁷ and 10⁵ respectively, so signal intensity cannot be compared by color alone. Published in 2020, <sub>[![Retracted](assets/retracted-en.svg)][rab22a-retraction]</sub><sup><a name="cite-rab22a-retraction" href="#ref-rab22a-retraction">20</a></sup><sub>![(as of 12/22/2026)](assets/as-of-2026-12-22-en.svg)</sub>.

This wave of scrutiny has brought more attention to research integrity and public oversight—making science more transparent and helping researchers catch and correct previously unnoticed mistakes.

**At the same time, [data anomalies in papers can stem from deliberate fabrication or honest error][carlisle]<sup><a name="cite-carlisle" href="#ref-carlisle">21</a></sup>, and [differences in experimental outcomes can also arise from inherent scientific uncertainty][replicability]<sup><a name="cite-replicability" href="#ref-replicability">22</a></sup>. Because misconduct allegations affect real reputations, reviewers and sleuths also bear responsibility for their conclusions: do not mistake a red flag for a verdict, and do not let emotion escalate into a trial by social media.**

> Although [exonerations help restore trust in a researcher][credibility]<sup><a name="cite-credibility" href="#ref-credibility">23</a></sup>, on social media, [the audience that sees the initial accusation is not always the audience that sees the later clarification][audience]<sup><a name="cite-audience" href="#ref-audience">24</a></sup>.
>
> [A survey commissioned by the U.S. Office of Research Integrity (ORI)][ori]<sup><a name="cite-ori" href="#ref-ori">25</a></sup> found that even when misconduct allegations were not substantiated, 20 of 52 respondents reported experiencing negative consequences both during and after the inquiry.

Yet for researchers, this moment is also an opportunity to re-examine our own work.

Everyone is accountable for their own research. **Before others check your paper, you must check it yourself.**

Reviewer-Zero gathers publicly documented forensic checks from established institutions and widely used tools—including ETH Zurich's SRI Lab, Data Colada, `scrutiny` / GRIM, statcheck, Elisabeth Bik / ORI, BMJ INSPECT-SR, and PPS / Crossref—and distills them into reusable paper-verification workflows packaged as standalone [Skill packs and offline scripts](METHODS.md), free for anyone to use and open for the community to improve together.

This project supports two primary use cases:

1. **Checking your own papers (drafts, submissions, or published work)**: Get scoped, objective findings along with verification and fix suggestions, check them against your original records, and revise manuscripts—or issue clarifications and corrections—to improve paper quality.
2. **Reviewing others' published papers**: Run the same publicly documented checks to flag potential discrepancies that warrant further human verification, supporting objective, reproducible academic review.

Whether used for self-checks or peer verification, automated screening has clear limits; our goal is to build a practical tool that benefits the research community, supporting both research integrity and higher paper quality.

**Every first author should be Reviewer #0.**

## Contributing & License

Reviewer-Zero is in its early release, and community contributions are welcome.

### Ways to Contribute

1. **Add detection methods**: Package a publicly documented workflow from an established group or tool as a standalone Skill (`skills/<institution>/`) with primary sources and reproduction boundaries → [Submit an Institutional Method](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-method.yml) or open a PR.
2. **Improve existing methods**: Add sub-checks, refine false-positive boundaries, contribute synthetic unit tests, or improve documentation and the [self-check checklist (中文)](CHECKLIST.md) → open a PR directly.
3. **Share self-check results**: Share verified public cases (with exact paper versions and author responses) or turn unpublished issues you caught during self-checks into **anonymized synthetic fixtures** → [Submit a Public Case](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-case.yml).

### Guidelines

- **Objective and neutral**: Report only reproducible observations, locations, and common benign explanations—never infer intent or make accusations.
- **Read-only and offline by default**: Scripts must never modify source files or upload unpublished text/data (any online metadata lookup requires an explicit `--online` flag).
- **No private data & passing tests**: Never include unpublished manuscript text or PII; run `python3 -m unittest discover -s tests` before opening a PR.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contribution workflow and [AGENTS.md](AGENTS.md) for AI coding agent conventions.

Original compilation on this page is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), attributed to Reviewer-Zero contributors. Project code is licensed under the [MIT License](LICENSE). Rights to all cited materials belong to their respective authors.

## References

<details>
<summary>View all 25 references</summary>

1. *Xinhua* (2026-05-27). [How readers and students helped a science blogger investigate published data](https://www.news.cn/20260527/190c6b4b3fff4092b7af7f3faeea41f5/c.html).
2. *Nature* (2026-06-12). [How online scrutiny of published data prompted university investigations in China](https://www.nature.com/articles/d41586-026-01902-0).
3. *Nanfang Daily* (2026-05-31). [Sun Yat-sen University reports findings on disputed images and data](https://epaper.nfnews.com/nfdaily/html/202605/31/content_10171969.html).
4. *Caixin* (2026-07-30). [Two retractions and one correction following public scrutiny of papers in Nature journals](https://science.caixin.com/m/2026-07-30/102469464.html).
5. *China Science Daily* (2026-12-04). [Authors respond to questions on PubPeer about differences between source data tables](https://wap.sciencenet.cn/mobile.php?cat=yaowen&id=575834&mobile=1&type=detail).
6. *The Paper* (2026-12-16). [Fudan University reports its findings after a reader questioned spreadsheet formulas](https://www.thepaper.cn/newsDetail_forward_34715316).
7. *The Paper* (2026-12-15). [How economists used archival records and shared their checks online after a retraction](https://www.thepaper.cn/newsDetail_forward_34694299).
8. *The Scientist* (2026-12). [Researchers debate the interpretation of a large-scale screen for random numbers in published data](https://www.the-scientist.com/a-startup-s-claim-that-500-papers-contain-random-data-divides-scientists-75411).
9. *Fortune* (2026-01-21). [An independent review flags suspect citations in NeurIPS 2025 papers](https://fortune.com/2026/01/21/neurips-ai-conferences-research-papers-hallucinations/).
10. *SAI Labs* (2026-07-22). [How much science is verifiable? Results from replicating ICML 2026 oral papers](https://sai.science/blog/how-much-science-is-verifiable).
11. <a name="ref-sri"></a>N. Mündler, J. Dekoninck, and M. Vechev (2026-12-18). [Numerical Irregularities in ICLR 2027 Submissions](https://eth-sri.github.io/blog/iclr2027-irregularities). SRI Lab, ETH Zurich. See the [Agent-Reflex section][sri]. [↩](#cite-sri)
12. <a name="ref-agent-figure"></a>G. Dong et al. (2026-10-13). [Agent-Reflex: Teaching Language Agents to Act Reflectively][agent-figure]. arXiv:2610.17953v1, p. 9, Fig. 4(b). [↩](#cite-agent-figure)
13. <a name="ref-agent-draft"></a>RUC-NLPIR (2026-12-21). [Correction to Figure 4(b), draft for author review][agent-draft] (title translated from Chinese). See `correction/CORRECTION_DRAFT_zh.md` in the archive. [↩](#cite-agent-draft)
14. <a name="ref-agent-withdrawal"></a>G. Dong et al. (2026-12-21). [Withdrawal notice for Agent-Reflex][agent-withdrawal]. arXiv:2610.17953v2. [↩](#cite-agent-withdrawal)
15. <a name="ref-hdac6-report"></a>Biomart.cn (2026-04-17). [A closer look at the Nature paper that prompted Tongji University’s response][hdac6-report] (title translated from Chinese). [↩](#cite-hdac6-report)
16. <a name="ref-hdac6-data"></a>J. Jin et al. (2024). [Human HDAC6 senses valine abundancy to regulate DNA damage](https://www.nature.com/articles/s41586-024-08248-5). *Nature* (retracted). See cells `D5:E39` in the [source data for Fig. 4c][hdac6-data]. [↩](#cite-hdac6-data)
17. <a name="ref-hdac6-retraction"></a>*Nature* (2026-07-29). [Retraction Note: Human HDAC6 senses valine abundancy to regulate DNA damage][hdac6-retraction]. Vol. 656, p. 1064. [↩](#cite-hdac6-retraction)
18. <a name="ref-rab22a-report"></a>Biomart.cn (2026-05-06). [Sun Yat-sen University responds to allegations of research fraud in a Nature Portfolio journal][rab22a-report] (title translated from Chinese). [↩](#cite-rab22a-report)
19. <a name="ref-rab22a-figure"></a>D. Liao et al. (2020). [Chromosomal translocation-derived aberrant Rab22a drives metastasis of osteosarcoma](https://www.nature.com/articles/s41556-020-0522-z). *Nature Cell Biology* (retracted). See [Fig. 3, panels f and i][rab22a-figure]. [↩](#cite-rab22a-figure)
20. <a name="ref-rab22a-retraction"></a>*Nature Cell Biology* (2026-10-01). [Retraction Note: Chromosomal translocation-derived aberrant Rab22a drives metastasis of osteosarcoma][rab22a-retraction]. Vol. 28, p. 2414. [↩](#cite-rab22a-retraction)
21. <a name="ref-carlisle"></a>J. B. Carlisle (2017). [Data fabrication and other reasons for non-random sampling in 5087 randomised, controlled trials in anaesthetic and general medical journals][carlisle]. *Anaesthesia*, 72(8), pp. 944–952. [↩](#cite-carlisle)
22. <a name="ref-replicability"></a>National Academies of Sciences, Engineering, and Medicine (2019). [Replicability][replicability]. In *Reproducibility and Replicability in Science*, Chapter 5, especially pp. 85–86, 90. The National Academies Press. [↩](#cite-replicability)
23. <a name="ref-credibility"></a>T. Greitemeyer and C. Sagioglou (2015). [Does Exonerating an Accused Researcher Restore the Researcher’s Credibility?][credibility] *PLOS ONE*, 10(5), e0126316. [↩](#cite-credibility)
24. <a name="ref-audience"></a>S. Carton et al. (2015). [Audience Analysis for Competing Memes in Social Media][audience]. *Proceedings of the Ninth International AAAI Conference on Web and Social Media*, pp. 41–50. [↩](#cite-audience)
25. <a name="ref-ori"></a>Research Triangle Institute (1996-06-30). [Survey of Accused but Exonerated Individuals in Research Misconduct Cases](https://ori.hhs.gov/publications-survey-accused-exonerated). Final report for the U.S. Office of Research Integrity. See [p. 17](https://ori.hhs.gov/sites/default/files/exonerated_body.pdf#page=17) for the respondent count and [p. 20][ori] for the discussion of Table 5. [↩](#cite-ori)

[Back to the introduction](#overview-sources)

</details>

[sri]: https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq
[agent-figure]: https://arxiv.org/pdf/2610.17953v1#page=9
[agent-draft]: https://github.com/RUC-NLPIR/Agent-Reflex/blob/f494557d7d66adc333771b071a9721f5fc21c142/experiment_results_bundle.zip
[agent-withdrawal]: https://arxiv.org/abs/2610.17953v2 "View the arXiv withdrawal notice"
[hdac6-report]: https://www.biomart.cn/news/113/3262637.htm
[hdac6-data]: https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-024-08248-5/MediaObjects/41586_2024_8248_MOESM7_ESM.xlsx
[hdac6-retraction]: https://www.nature.com/articles/s41586-026-10942-5 "View the Nature retraction notice"
[rab22a-report]: https://www.biomart.cn/news/113/3264967.htm
[rab22a-figure]: https://www.nature.com/articles/s41556-020-0522-z/figures/3
[rab22a-retraction]: https://www.nature.com/articles/s41556-026-02090-9 "View the Nature Cell Biology retraction notice"
[carlisle]: https://pubmed.ncbi.nlm.nih.gov/28580651/
[replicability]: https://www.nationalacademies.org/read/25303/chapter/8
[credibility]: https://doi.org/10.1371/journal.pone.0126316
[audience]: https://doi.org/10.1609/icwsm.v9i1.14632
[ori]: https://ori.hhs.gov/sites/default/files/exonerated_body.pdf#page=20

![Reviewer-Zero](assets/reviewer-zero.svg)

## Reviewer-Zero: Spot Potential Issues Before They Do.

[![License: MIT](https://img.shields.io/github/license/PeerPatch/Reviewer-Zero)](LICENSE)

[English](README.md) | **中文**

从自然科学到计算机科学，互联网上正掀起一股学术打假的风潮。<sup><a name="overview-sources" href="#references">[1–11]</a></sup>

<a name="自查案例"></a>

- **[将 `np.random.default_rng` 的随机种子设为 7，逐点重建了一篇 ICLR 2027 投稿中的 24 条训练曲线][sri]**<sup><a name="cite-sri" href="#ref-sri">11</a></sup><br>苏黎世联邦理工学院 SRI 实验室用 `np.random.default_rng(7)` 初始化随机数生成器，将生成的噪声叠加到趋势函数上，重建了 [Agent-Reflex 初版图 4(b)](cases/agent-reflex.md)<sup><a name="cite-agent-figure" href="#ref-agent-figure">12</a></sup>。作者在[更正草稿][agent-draft]<sup><a name="cite-agent-draft" href="#ref-agent-draft">13</a></sup>中说明制图时误用了占位曲线。arXiv 预印本<sub>[![目前已撤回](assets/preprint-withdrawn.svg)][agent-withdrawal]</sub><sup><a name="cite-agent-withdrawal" href="#ref-agent-withdrawal">14</a></sup><sub>![（截至 12/22/2026）](assets/as-of-2026-12-22.svg)</sub>。
- **[模型合并实验中，一行基线的 8 项成绩均比早先论文中的对应值低 20 个百分点](cases/dp-merging.md)**。案例附两篇论文的复算方法，并检查视觉与语言任务之间的小数位对应关系。
- **[《Nature》正刊论文的两列数据连续 35 行相差 0.30 个百分点][hdac6-report]**<sup><a name="cite-hdac6-report" href="#ref-hdac6-report">15</a></sup><br>这项 DNA 损伤研究的[图 4c 源数据表（XLSX）][hdac6-data]<sup><a name="cite-hdac6-data" href="#ref-hdac6-data">16</a></sup>中，`D5:D39` 和 `E5:E39` 分别记录了 shHDAC6 组在 0 h 和 24 h 的 γH2AX 阳性细胞比例。按原表行序逐行相减，差值恒定。该论文发表于 2024 年，<sub>[![目前已撤稿](assets/retracted.svg)][hdac6-retraction]</sub><sup><a name="cite-hdac6-retraction" href="#ref-hdac6-retraction">17</a></sup><sub>![（截至 12/22/2026）](assets/as-of-2026-12-22.svg)</sub>。
- **[《Nature Cell Biology》论文中，不同实验组的小鼠活体成像底图高度相似][rab22a-report]**<sup><a name="cite-rab22a-report" href="#ref-rab22a-report">18</a></sup><br>这项骨肉瘤转移研究的[图 3f 右上角与图 3i 左下角][rab22a-figure]<sup><a name="cite-rab22a-figure" href="#ref-rab22a-figure">19</a></sup>显示出相似的小鼠轮廓与前肢位置。两图的色标倍率分别为 10⁷ 和 10⁵，不能仅凭颜色比较信号强度。该论文发表于 2020 年，<sub>[![目前已撤稿](assets/retracted.svg)][rab22a-retraction]</sub><sup><a name="cite-rab22a-retraction" href="#ref-rab22a-retraction">20</a></sup><sub>![（截至 12/22/2026）](assets/as-of-2026-12-22.svg)</sub>。

这波风潮让更多人关注学术诚信、参与学术监督，有助于让学术研究更加透明，也能帮助研究者及时发现并纠正此前未察觉的错误。

**与此同时，[论文中的数据异常可能源于蓄意造假，也可能源于无意疏漏][carlisle]<sup><a name="cite-carlisle" href="#ref-carlisle">21</a></sup>，而[实验结果的差异还可能源于研究本身的不确定性][replicability]<sup><a name="cite-replicability" href="#ref-replicability">22</a></sup>。学术不端指控事关他人声誉，核查者也应对自己的结论负责，避免将疑点当作定论，避免将情绪放大成一场舆论审判。**

> 尽管[澄清有助于恢复人们对研究者的信任][credibility]<sup><a name="cite-credibility" href="#ref-credibility">23</a></sup>，但在社交媒体上，[看到最初质疑的人，未必也能看到后来的澄清][audience]<sup><a name="cite-audience" href="#ref-audience">24</a></sup>。
>
> [美国科研诚信办公室（ORI）委托的一项调查][ori]<sup><a name="cite-ori" href="#ref-ori">25</a></sup>显示，尽管学术不端指控最终均未获证实，52 名相关受访者中，仍有 20 人表示，自己在调查期间和结案后都受到了负面影响。

然而，对于研究者而言，这波风潮实际上也提供了一个重新审视自身研究的机会。

每个人都要为自己的研究负责。**在别人检查你的论文之前，你必须自己检查。**

Reviewer-Zero 收集了苏黎世联邦理工（ETH Zurich）SRI 实验室等知名机构与常用检测工具（Data Colada、`scrutiny` / GRIM、statcheck、Elisabeth Bik / ORI、BMJ INSPECT-SR、PPS / Crossref）的公开核查方法，提炼出可复用的论文核查流程，封装在 [Skill 套装与离线脚本](METHODS.md) 中，供大家自由使用，也欢迎社区共同完善。

本项目主要面向两类使用场景：

1. **检查自己的论文（初稿、待投稿或已发表）**：获取有限范围内的客观检测结果与排查修复建议，对照原始记录及时修订文稿，或对已发表论文作出澄清与更正，提升论文质量。
2. **复核他人已发表的论文**：基于同样的公开方法运行检测，标注可能需要进一步人工核实的疑点线索，为客观、可复现的学术复核提供参考。

无论用于自查还是复核，自动化检测的范围都是有限的；我们希望让它成为一个利好学术共同体的实用工具，兼顾学术诚信与论文质量的提升。

**Every first author should be Reviewer #0.**

<a name="参与和许可"></a>

## 参与共建与许可

Reviewer-Zero 目前处于初版阶段，欢迎社区参与共建。

### 参与方式

1. **补充检测方法**：将权威研究团队或公认工具公开的核查流程整理为独立 Skill（`skills/<institution>/`），附公开出处与复现边界说明 → [提交机构方法](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-method.yml) 或 PR。
2. **完善已有的方法**：为已有 Skill 补充子检测项、修正误报边界、添加合成数据测试，或完善中英文说明与[自查清单](CHECKLIST.md) → 直接提交 PR。
3. **分享自查结果**：分享附有公开论文版本与作者回应的核查案例，或将自查中发现的未发表问题脱敏抽象为**匿名合成测试样例** → [提交公开案例](https://github.com/PeerPatch/Reviewer-Zero/issues/new?template=submit-case.yml)。

### 基本规范

- **客观中立**：只报告可复现的观测值、定位与常见无害解释，不作动机推断或定性指控。
- **只读且默认离线**：脚本不修改源文件，不上传未发表文稿或原始数据（联网元数据查询须显式开启 `--online`）。
- **无隐私数据与测试通过**：不提交未发表稿件原文或可识别信息；提交 PR 前运行 `python3 -m unittest discover -s tests` 确认全部通过。

详细贡献流程见英文[贡献指南](CONTRIBUTING.md)（AI Agent 协作规范见 [AGENTS.md](AGENTS.md)）。

本页原创整理按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可，署名 Reviewer-Zero contributors。项目代码采用 [MIT](LICENSE) 许可。所引材料的权利归原作者。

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

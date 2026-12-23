[← 返回项目介绍](README_zh.md) · [英文机构方法与 Skill 总表](METHODS.md)

# 投稿前自查清单

以拟投稿的 PDF 为准，从以下五类核查中选择适用项（各类对应的可复用英文机构 Skill 见 [METHODS.md](METHODS.md)）。发现数据或图像不一致时，记录图表编号、源文件版本及处理步骤。修正后同步核对正文、图注和补充材料。

## 1. 训练曲线与随机序列

- [ ] 从运行日志重新绘图。逐条核对运行编号、随机种子和训练步数，确认均值的计算、平滑处理和误差带的含义都与图注一致。

- **固定随机种子重建曲线**　按候选公式和采样顺序重建曲线波动，逐点计算误差，再改变种子进行对照。[Agent-Reflex 复算过程](cases/agent-reflex.md) · [苏黎世理工SRI实验室原始核查](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq)
- **二阶差分与噪声比对**　对相邻训练步的变化量再次求差，以减弱平滑趋势的影响，再比较观测序列与候选序列的二阶差分。[SRI · BRIDGE](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-t09qJcvW7h)
- **散点坐标与采样顺序**　逐点核对两组散点的横坐标，再检验同一随机数生成器的后续输出能否解释纵向偏移。[SRI · AIS-Bench](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-RT78MFtfKQ)

## 2. 图像来源与跨图复用

- [ ] 按样本编号和实验条件逐张核对原图。若多组实验共用对照，确认图注已说明共用的范围和原因。

- **整图复用**　并排比对不同实验组的图像，检查细胞、斑点或条带的空间分布是否重合，再核对图注是否说明共用对照。[Elisabeth Bik 的筛查记录](https://scienceintegritydigest.com/2019/11/23/scanning-for-duplications/)
- **裁剪、旋转或翻转后复用**　统一图像方向并对齐重叠区域，检查局部纹理是否一致。[《Nature Medicine》补充图 11d 和 12h](https://www.nature.com/articles/s41591-024-02935-6)
- **跨论文复用**　找出两篇论文中相同的图像区域，核对两处的样本、实验条件和来源标注。[《Nature Medicine》 图 4n](https://www.nature.com/articles/s41591-024-02935-6)

## 3. 图像裁剪与拼接

- [ ] 对照未处理的原图和最终排版，核对裁剪边界与图像处理记录。若有拼接，确认图中已标明拼接位置，图注也有说明。

- **局部重复**　放大同一张图，比较不同位置的细胞排列和周围的背景纹理，寻找成块重复的区域。[Bik · 第三类重复](https://scienceintegritydigest.com/2019/11/23/scanning-for-duplications/)
- **拼接边界**　对整幅图像统一调整显示亮度和对比度，检查条带之间的背景是否连续，再对照未裁剪的原图。[图像核查方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC12174801/) · [《Nature Communications》图 2g](https://www.nature.com/articles/s41467-023-38298-8)
- **背景纹理**　定位背景纹理突变的区域，对照原始图像核查变化来源。[《Nature》正刊图 2c 和补充图 4](https://www.nature.com/articles/s41586-024-07691-8)

## 4. 原始记录与数据版本

- [ ] 按样本编号对齐原始数据、分析用表和补充材料。检查重复行、缺失值和筛选条件，确认每处差异都有对应的处理记录。

- **连续数值重复**　找出不同样本中整段同序出现的数值，再查是否发生了复制、粘贴或行列错位。[Science Detective · 鱼体长度数据](https://www.sciencedetective.org/scientific-datasets-are-riddled-with-copy-paste-errors/)
- **同一记录跨表比对**　按样本和测量条件对齐两张表，只列出变化的单元格，检查差异是否集中在特定取值范围。[PubPeer · Nav1.6](https://pubpeer.com/publications/F4D1EA0330551BBF1E3DAE5CDBC329)
- **末位数字分布**　比较同一批受试者两次填报的里程数，核对末尾为 00 或 000 的记录占比是否变化。[Data Colada · 里程记录](https://datacolada.org/98)

<details>
<summary>延伸阅读 · 源数据与图像的交叉核对</summary>

**同一批测量数据在两张图中为何出现数值差异？**

针对《Nature》正刊发表的 [Nav1.6 研究](https://www.nature.com/articles/s41586-026-10661-x)，[PubPeer 读者](https://pubpeer.com/publications/F4D1EA0330551BBF1E3DAE5CDBC329)逐项比对了图 1c 和扩展数据图 5e 中的同一批记录。404 个数值中，380 个一致，24 个存在差异。[作者回应](https://wap.sciencenet.cn/mobile.php?cat=news&id=575834&mobile=1&type=detail)称，差异涉及拟合前对饱和区数据点的筛选及上传的文件版本。

自查时按记录编号定位差异，依据最终版筛选规则复算，确认图像与上传的源数据表已同步更新。

**数据表与实验图像分别需要核查什么？**

《Nature》正刊一项[水稻免疫研究](https://www.nature.com/articles/s41586-024-07418-9)的[撤稿说明](https://www.nature.com/articles/s41586-026-11517-0)指出，图 1c、1f 等的源数据存在重复数值和异常，扩展数据图 6a 另有图像重复。作者说明在数据录入和汇编过程中出现了错误。

自查时先逐项比对源数据，再根据样本编号和实验分组核实重复图像区域的来源。

</details>

## 5. 表格与统计结果

- [ ] 依据各次实验记录复算表格中的结果。报告重复次数与结果选取规则，区分最优值和均值，注明“±”对应的统计量，如标准差（SD）或标准误（SE）。

- **汇总值复算**　依据各分项的权重与缺失值处理规则重算总分，核对汇总值与报告值的差异是否可由舍入解释。[SRI · SAPO 表 2](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-JCbLToErpJ)
- **均值与样本量的一致性**　对于等权整数评分，可根据样本量和显示精度判断报告均值是否对应某个整数总分。例如，3 人各给出一个整数评分，均值保留两位小数时不可能为 2.50。[GRIM 研究](https://doi.org/10.1177/1948550616673876)
- **显著性检验复算**　依据检验统计量和自由度重算 *p* 值，核对单侧或双侧检验设置、多重比较校正方法及其对显著性结论的影响。[statcheck 研究](https://doi.org/10.3758/s13428-015-0664-2)

[查看自查案例](README_zh.md#自查案例) · [参与和许可](README_zh.md#参与和许可)

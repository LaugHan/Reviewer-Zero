[← 返回自查案例](../README_zh.md#自查案例)

# 随机种子设为 7，逐点重建 Agent-Reflex 的 24 条训练曲线

**案例一 · 训练奖励曲线复核**　更新于 2026 年 12 月 22 日

训练曲线上的每个数值，都应当能追溯到相应的运行日志和数据处理步骤。以 Agent-Reflex 初版图 4(b) 为例，我们先核对单步均值，再检验曲线间的偏移量能否由同一伪随机序列重建，最后对照作者补充的训练记录复核正文结论。

[训练曲线自查清单](#训练曲线自查清单) · [复核脚本](agent-reflex/verify.py)

## 案例材料

| 项目 | 内容 |
| --- | --- |
| 论文 | [Agent-Reflex: Teaching Language Agents to Act Reflectively](https://arxiv.org/abs/2610.17953v1) |
| 会议投稿 | [ICLR 2027 · OpenReview #16789](https://openreview.net/forum?id=pIJ0FMoWhq) |
| 原始核查来源 | [苏黎世理工SRI实验室](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq)（[ETH Zurich, Secure, Reliable, and Intelligent Systems Lab](https://www.sri.inf.ethz.ch/)），2026 年 12 月 18 日 |
| 核查对象 | [初版 PDF 第 9 页 · 图 4(b)](https://arxiv.org/pdf/2610.17953v1#page=9) 及第 4.3 节对训练稳定性的解释 |
| 后续进展（截至 2026-12-22） | 作者于 2026 年 12 月 21 日[撤回 arXiv 预印本](https://arxiv.org/abs/2610.17953v2)，并已公开[更正草稿和训练记录摘录](https://github.com/RUC-NLPIR/Agent-Reflex/blob/f494557d7d66adc333771b071a9721f5fc21c142/experiment_results_bundle.zip)。 |

> 作者在公开的更正草稿中说明，制图时误用了占位曲线。本页的复算检验图中数值之间的关系，无法据此推断实际训练过程或作者动机。

## 单步核查

论文用图 4(b) 比较了 6 种算法。初版第 4.3 节提到，当 GRPO 和 SEED 的训练奖励趋于平稳时，ORPO 仍在提升，并将这一表现归因于训练中使用的置信度加权。

### ORPO 第 16 步的粗线读数低于三条细线的最小值

图中每种算法对应 1 条粗线和 3 条细线。若粗线表示三条细线在每个训练步的算术平均值，其数值应落在同一步三个读数的最小值与最大值之间。

以 ORPO 第 16 步为例，三条细线的读数约为 70.16%、70.87% 和 69.26%。根据 PDF 中未舍入的坐标计算，均值约为 **70.10%**。粗线读数为 **68.63%**，低于三条细线中的最小值。

该点与逐步算术平均值不符。复核时还需确认纳入汇总的运行编号、训练步对齐方式、平滑算法及其参数，并核对图注是否准确描述了计算过程。

### 随机种子 7 重现了第 6 步的下降幅度

[苏黎世理工SRI实验室](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq)报告，将同一伪随机序列生成的噪声叠加到趋势函数上，可以重建图中 24 条曲线。下面两行调用分别初始化 [NumPy 随机数生成器](https://numpy.org/doc/stable/reference/random/generator.html)并生成标准正态随机数。

```python
import numpy as np

rng = np.random.default_rng(7)
z = rng.standard_normal((6, 4, 101))
```

数组的三个维度依次对应 6 种算法、每种算法的 4 条曲线和第 0–100 步。生成器只初始化一次。**种子 7 用于重建绘图噪声，无法据此推断模型训练时使用的随机种子。**

ORPO 的第一条细线从第 5 步的 67.01% 降至第 6 步的 **62.86%**。将上述随机数代入重建公式，种子 7 重现了这次下降的时间和幅度。固定趋势参数，仅将种子改为 1，第 6 步的重建值为 65.58%。

![图 4(b) 局部对照。种子 7 重现了第 6 步的低谷，种子 1 的曲线在同一步上升。](agent-reflex/step-6.png)

*横轴为训练步数，纵轴为训练奖励。蓝色实线按初版 PDF 的坐标重绘，橙色虚线为重建结果。这里截取第 0 至 30 步。*

<details>
<summary>查看图 4(b) 的全部 24 条曲线</summary>

![图 4(b) 重绘。六种方法各有一条粗线和三条细线，训练后期 ORPO 粗线高于另外五条粗线。](agent-reflex/figure-4b.png)

*坐标来自论文初版。为便于区分各组，重绘时调整了颜色和线宽。*

</details>

## 全图核查

按 SRI 的[重建公式](https://www.sri.inf.ethz.ch/assets/blog/iclr2027-irregularities/pIJ0FMoWhq/t2_code_orpo.webp)，每组的第一段随机数用于构造粗线，其余三段决定细线相对粗线的偏移。将同一步的细线读数减去粗线读数，即可消去共同趋势，独立检验偏移量。

从初版 PDF 的矢量路径中提取坐标。以 ORPO 第 6 步为例，第一条细线为 62.86%，粗线为 66.49%，观测偏移量约为 **−3.63 个百分点**。复核时，将各步的观测偏移量与公式给出的预测值逐一比较。

![ORPO 第一条细线与粗线的差值。种子 7 重建的偏移量与论文吻合 100 步，种子 1 吻合 0 步。](agent-reflex/offsets.png)

*横轴为训练步数。观测偏移量与预测偏移量的绝对误差小于 10⁻⁶ 个百分点时，记为匹配。*

排除共同起点后，6 种算法各有 3 条细线，每条比较 100 步，共 1,800 个偏移量。[逐点复算](agent-reflex/verify.py)的结果如下。

| 随机种子 | 匹配数 / 偏移量总数 | 平均绝对误差（百分点） |
| ---: | ---: | ---: |
| 7 | **1,800 / 1,800** | 4.71 × 10⁻⁸ |
| 1（对照） | **0 / 1,800** | 0.909 |

两次复算使用相同的生成顺序和缩放公式。偏移量检验无需拟合趋势参数，全图坐标重建则需要估计每条粗线的趋势系数。

## 仅凭图 4(b) 无法将后期上升归因于置信度加权

在 SRI 的[重建公式](https://www.sri.inf.ethz.ch/assets/blog/iclr2027-irregularities/pIJ0FMoWhq/t2_code_orpo.webp)中，ORPO 的趋势函数包含一个特有的增量项，从第 20 步后开始增大。即使不输入训练日志，这一项也能产生后期上升的趋势。因此，仅凭图 4(b) 无法将后期上升归因于置信度加权。

### 作者说明和补充记录

作者在[公开材料包](https://github.com/RUC-NLPIR/Agent-Reflex/blob/f494557d7d66adc333771b071a9721f5fc21c142/experiment_results_bundle.zip)的更正草稿中说明，图 4(b) 误用了占位曲线，并撤回依据该图作出的比较性表述。补充材料提供了 GRPO、NoisyAgent RL、SEED 和 ORPO 各一条训练轨迹，未提供 DAPO 和 REINFORCE++ 的对应记录。

更正图中的粗线表示单次运行的指数加权移动平均（EWMA，α = 0.12）。由于 ORPO 缺少第 100 步的训练奖励，下表在四种方法均有记录的第 1–99 步内，对各步的总体训练奖励（`critic/score/mean`）等权求平均。

| 方法 | GRPO | NoisyAgent RL | SEED | ORPO |
| --- | ---: | ---: | ---: | ---: |
| 总体训练奖励均值 | 71.72% | 71.83% | 71.56% | 69.02% |

这些记录不足以支持原图中 ORPO 领先的结论。各方法的训练条件存在差异，且每种方法仅提供一条轨迹，无法据此推断算法的总体性能排名。

2026 年 12 月 21 日，作者在 [arXiv 撤回说明](https://arxiv.org/abs/2610.17953v2)中写道，部分计算错误需要进一步核实。

<a name="怎样检查自己的图"></a>

## 训练曲线自查清单

- [ ] **追溯数据来源。** 从定稿 PDF 中选取一条曲线，根据图例和绘图脚本确认运行编号、日志和数据版本，排除占位图或历史版本误用。
- [ ] **复算关键点。** 分别选取一个转折点和一个非转折点，按实际的对齐、筛选、平滑和汇总顺序复算。在图注中说明每条曲线的含义及纳入的运行次数。
- [ ] **从日志重新绘图。** 核对图例、文件路径与数据版本，确认导出 PDF 中的图与重新生成的结果一致。
- [ ] **核对结论。** 检查正文和摘要中引用该图的表述。若更新后的记录不足以支持某项比较，应限定结论的适用范围或撤回相应表述。

投稿前自查应优先依据原始日志。以下脚本针对 Agent-Reflex 初版图 4(b) 的坐标结构和重建公式编写。

---

<details>
<summary>复算本案例 · 数据来源和 Python 代码</summary>

将[初版论文](https://arxiv.org/pdf/2610.17953v1)保存为仓库根目录下的 `agent-v1.pdf`，在该目录运行[复核脚本](agent-reflex/verify.py)。

```bash
python3 -m pip install numpy pypdf
python3 cases/agent-reflex/verify.py agent-v1.pdf
```

**偏移量检验**　脚本读取 PDF 第 9 页的矢量路径，保留裁剪框外的坐标。每条曲线包含 101 个点。第 0 步的共同起点为 64%，因此只比较第 1–100 步。以下代码可在 PDF 所在目录单独运行，复算 1,800 个偏移量。

```python
import numpy as np
from pypdf import PdfReader

page = PdfReader("agent-v1.pdf").pages[8]
figure = page["/Resources"]["/XObject"]["/Im8"]
paths = []
for line in figure.get_data().splitlines():
    if line.endswith(b" m"):
        paths.append([])
    if line.endswith((b" m", b" l")):
        paths[-1].append(float(line.split()[-2]))
y = np.array([p for p in paths if len(p) == 101])
assert y.shape == (24, 101)

# 前 18 条是细线，后 6 条是粗线。图框高 144.0576，纵轴跨度 20 个百分点。
fine = y[:18].reshape(6, 3, 101)
observed = (fine - y[18:, None])[:, :, 1:] * 20 / 144.0576
for seed in (7, 1):
    z = np.random.default_rng(seed).standard_normal((6, 4, 101))
    predicted = z[:, 1:, 1:] * 1.35 * (1 - np.arange(1, 101) / 130)
    print(seed, (np.abs(observed - predicted) < 1e-6).sum())
```

**全图重建**　按 SRI 公式将随机种子设为 7，以每条粗线的 101 个点通过最小二乘法估计两个趋势系数，再固定系数，以种子 1 作为对照。全图共 2,424 个点，种子 7 的最大绝对误差约为 8.53 × 10⁻⁸ 个百分点。该误差包含拟合所用的坐标点，不能解释为样本外预测误差。

**复算作者补充数据**　将[公开材料包](https://github.com/RUC-NLPIR/Agent-Reflex/blob/f494557d7d66adc333771b071a9721f5fc21c142/experiment_results_bundle.zip)保存到仓库根目录。脚本只读包内的 `correction/data/training_scores_1_100_raw.csv`。作者说明见 `correction/CORRECTION_DRAFT_zh.md`。

```bash
python3 cases/agent-reflex/verify.py agent-v1.pdf --bundle experiment_results_bundle.zip
```

**复核其他曲线**　安装 Matplotlib 后可用[绘图脚本](agent-reflex/figures.py)重绘对照图。以下命令选取 SEED 的第 2 条细线。省略 `--method` 和 `--line` 时默认绘制 ORPO 的第 1 条细线。

```bash
python3 -m pip install matplotlib
python3 cases/agent-reflex/verify.py agent-v1.pdf --figures plots --method SEED --line 2
```

</details>

<details>
<summary>随机序列重建的适用条件与局限</summary>

示意图或模拟实验可以使用随机数生成数据。对于标注为多次独立运行的曲线，应先确认横坐标可对齐，再核对每条曲线相对参考线的偏移方向和幅度。记录检验过的种子、公式和绘图顺序，条件允许时预留部分曲线作独立验证。

本例的采样顺序与噪声尺度只适用于初版图 4(b)。相似的趋势或相同的随机种子本身不足以判定数据来源。未能重建曲线也不能替代对原始记录的核查。

</details>

<details>
<summary>分享复核方法或更正本页内容</summary>

如需补充其他算法的复算结果，请在 [Issue](https://github.com/PeerPatch/Reviewer-Zero/issues/new) 或 Pull Request 中附上论文版本、图号、计算步骤与结果，注明与本页记录一致或存在差异的部分。

核查记录可按「原始发现」「独立复核」「补充或纠正」分别署名，并保留原始链接。

</details>

[← 返回自查案例](../README_zh.md#自查案例)

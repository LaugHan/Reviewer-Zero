# 投稿前自查 · 34 种方法

**从一张图、一张表或一项关键结论开始。** 每种方法均列出所需材料、核查步骤、记录要点、复核条件及公开依据。可独立使用，也可借助[论文自查 Skill](skills/paper-self-check/SKILL.md) 复核。

| 核查对象 | 方法数 | 代表性问题 |
|---|---:|---|
| [数据与统计](skills/paper-self-check/references/data.md) | 15 | [两列观测值为何连续 35 行相差 0.30 个百分点？](skills/paper-self-check/references/data.md#m05) · [同一随机序列能否重建多条训练曲线？](skills/paper-self-check/references/data.md#m06) |
| [实验图像](skills/paper-self-check/references/images.md) | 5 | [不同实验组的图像是否存在重叠区域？](skills/paper-self-check/references/images.md#m16) · [底图与信号是否来自同一次采集？](skills/paper-self-check/references/images.md#m20) |
| [研究设计](skills/paper-self-check/references/design.md) | 8 | [测试数据是否参与训练或模型选择？](skills/paper-self-check/references/design.md#m27) · [各对照方法的实验条件是否可比？](skills/paper-self-check/references/design.md#m28) |
| [正文与引文](skills/paper-self-check/references/writing.md) | 6 | [所引论文是否有后续更正？](skills/paper-self-check/references/writing.md#m30) · [现有证据能否支持摘要中的结论？](skills/paper-self-check/references/writing.md#m31) |

方法按核查原理归类。例如，整图复用、局部复用、旋转后复用及跨论文复用均归入方法 16。34 种方法中，5 种提供本地脚本，用于复算常见情形。适用条件、实验分组及差异成因仍需人工核实。

## 使用论文自查 Skill

下载或克隆本仓库，在支持读取本地文件的编程助手中打开项目，将以下示例中的文件名替换为实际路径。此方式无需安装 Skill。

> 请依据 `skills/paper-self-check/SKILL.md` 核查 `paper.pdf` 和 `results.csv`。先复算表 2 中的均值，再评估数据能否支持摘要中“优于所有基线”的结论。逐项列出原文位置、复算结果及需要补充的材料。保留原始文件不变。

也可以将完整的 [paper-self-check 目录](skills/paper-self-check)复制到助手的 Skill 目录，启用后通过 `$paper-self-check` 调用。仅提供 PDF 时，可检查文内一致性及指标定义。若复核需要训练日志或原始图像，应明确列出缺失材料。

本地脚本不联网。若使用云端助手，请先确认稿件和数据允许交给该服务处理。分享输出前，请检查文件名、列名和数值是否含有敏感信息。

## 本地复算示例

在仓库根目录使用 Python 3.9 或更高版本运行以下命令。输入为[合成数据](skills/paper-self-check/assets/example.csv)，无需提供未发表的稿件。

```bash
python3 skills/paper-self-check/scripts/check.py offset skills/paper-self-check/assets/example.csv A B
python3 skills/paper-self-check/scripts/check.py mean skills/paper-self-check/assets/example.csv avg run1 run2 run3
```

`offset` 检出第 2–5 行的 `A − B` 均为 0.30，应核查是否对整列应用了相同的校正值。`mean` 检出第 4 行的三次运行结果为 7、8、9，等权均值为 8，报告值为 7，应核查均值定义与公式引用。更正后重新导出数据并核对正文与附表。

<details>
<summary>查看 5 个本地检查命令</summary>

命令以 Skill 目录为起点。CSV 使用 UTF-8 和逗号分隔，第一行是唯一表头，行号从表头算起。数值直接写数字，百分数统一量纲。导出多行表头的工作簿时，留好工作表、原始行号和精度。

```bash
cd skills/paper-self-check

# 01 按唯一编号 id 对齐，比较 score 的变化
python3 scripts/check.py compare old.csv new.csv id score

# 05 查 A 减 B 完全相同的连续段，空值中断
python3 scripts/check.py offset table.csv A B --min-run 3

# 11 重算等权均值，报告值保留两位小数时可设绝对容差 0.005
python3 scripts/check.py mean table.csv avg run1 run2 run3 --tolerance 0.005

# 12 每人一个整数分，核对 3 人的均值能否为 2.50
python3 scripts/check.py grim 3 2.50

# 16 两张单面板展示图，比较旋转或翻转后的整图像素
python3 scripts/check.py image panel-a.png panel-b.png
```

前四项只用 Python 标准库。图像检查还需 `python3 -m pip install "Pillow>=9.1"`，仅用于单帧 8 位展示图，不能排除局部复用、缩放和重新压缩。脚本只读文件，结果写到终端。执行成功仅表示完成了限定的计算。

</details>

## 复核记录示例

| 位置与方法 | 观察或复算 | 可能的解释 | 下一步 |
|---|---|---|---|
| 示例 CSV 第 4 行 · 11 | 报告 7，等权均值 8 | 可能汇报了单次结果 | 查运行记录和公式，确认表头，复算后同步正文 |

分享新方法时，请说明所需材料、核查步骤、记录要点及复核条件，并附可查证的来源。现有方法的变体可直接补充示例。保留作者回应和后续更正，避免披露非公开数据或推断个人动机。

[返回项目介绍](README.md) · [分享方法或更正](https://github.com/PeerPatch/Reviewer-Zero/issues/new)

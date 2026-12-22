"""为 GitHub 案例页绘图。通过 verify.py --figures 调用。"""

import matplotlib
import matplotlib.patheffects as effects
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D


BLUE, ORANGE = "#1c59a8", "#c44d0c"
INK, MUTED = "#182c43", "#465d74"
COLORS = ("#687589", "#6257bc", "#178061", "#a7630b", "#147caa", "#ca3733")


def style(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dde5ed", linewidth=0.8)
    ax.tick_params(length=0, pad=7, colors=MUTED)
    for side, spine in ax.spines.items():
        spine.set_visible(side == "bottom")
        spine.set_color("#bed0e0")
    ax.set_xlabel("训练步数", color=MUTED, labelpad=6)


def comparison(height, title):
    fig = plt.figure(figsize=(11, height))
    fig.text(0.035, 1 - 0.32 / height, title, color=INK, size=16, weight="bold", va="center")
    handles = [Line2D([], [], color=BLUE, lw=3), Line2D([], [], color=ORANGE, lw=2, ls="--")]
    fig.legend(handles, ["论文原图", "随机数重建"], loc="center right", frameon=False,
               bbox_to_anchor=(0.985, 1 - 0.32 / height), ncol=2, labelcolor=INK)
    return fig


def overlay(ax, x, observed, predicted):
    style(ax)
    ax.plot(x, observed, color=BLUE, lw=2.8)
    ax.plot(x, predicted, color=ORANGE, lw=1.7, ls=(0, (3.6, 2.8)),
            path_effects=[effects.Stroke(linewidth=2.4, foreground="white"), effects.Normal()])


def draw(folder, methods, group, line, original, match, control, tol):
    folder.mkdir(parents=True, exist_ok=True)
    matplotlib.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC",
                            "WenQuanYi Zen Hei", "DejaVu Sans"],
        "font.size": 12, "axes.unicode_minus": False, "savefig.dpi": 175,
        "figure.facecolor": "white", "axes.facecolor": "white",
    })
    name = f"{methods[group]} · 细线 {line}"
    choices = [(7, match[group]), (1, control[group])]
    data = original[group]

    fig = comparison(4.7, f"{name} 的训练奖励（%）")
    for i, (seed, series) in enumerate(choices):
        ax = fig.add_axes([0.075 + i * 0.49, 0.17, 0.405, 0.57])
        ax.set_title(f"种子 {seed}", loc="left", color=INK, size=14, weight="bold", pad=12)
        ax.set_title(f"第 6 步重建值 {series[line, 6]:.2f}%", loc="right", color=MUTED, size=12, pad=12)
        ax.set(xlim=(-0.2, 30.2), ylim=(60, 76), yticks=range(60, 77, 4), xticks=range(0, 31, 6))
        ax.axvline(6, color="#829ab1", lw=1, ls="--")
        overlay(ax, np.arange(31), data[line, :31], series[line, :31])
        ax.plot(6, data[line, 6], "o", ms=9, mec=BLUE, mfc="white", mew=2)
        ax.plot(6, series[line, 6], "o", ms=6, mec="white", mfc=ORANGE)
    fig.savefig(folder / "step-6.png")
    plt.close(fig)

    fig = comparison(6.7, f"{name} 减粗线（百分点）")
    observed = data[line, 1:] - data[0, 1:]
    for i, (seed, series) in enumerate(choices):
        ax = fig.add_axes([0.07, 0.58 - i * 0.46, 0.90, 0.25])
        predicted = series[line, 1:] - series[0, 1:]
        hits = np.count_nonzero(np.abs(observed - predicted) < tol)
        ax.set_title(f"种子 {seed}", loc="left", color=INK, size=14, weight="bold", pad=9)
        ax.set_title(f"吻合 {hits} / 100", loc="right", color=MUTED, size=12, pad=9)
        ax.set(xlim=(1, 100), ylim=(-4, 4), yticks=range(-4, 5, 2), xticks=[1, 20, 40, 60, 80, 100])
        ax.axhline(0, color="#98abba", lw=1)
        overlay(ax, np.arange(1, 101), observed, predicted)
        if i == 0:
            ax.set_xlabel("")
    fig.savefig(folder / "offsets.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 5.4))
    fig.subplots_adjust(left=0.085, right=0.97, bottom=0.15, top=0.80)
    style(ax)
    ax.set(xlim=(0, 100), ylim=(62.5, 82.5), yticks=np.arange(62.5, 83, 2.5))
    ax.set_title("训练奖励（%）", color=MUTED, size=12, loc="left", pad=12)
    for color, group_data in zip(COLORS, original):
        ax.plot(group_data[1:].T, lw=1, color=color, alpha=0.22)
    for color, group_data, method in zip(COLORS, original, methods):
        ax.plot(group_data[0], color=color, lw=2.2, label=method)
    fig.legend(loc="upper center", ncol=6, frameon=False, columnspacing=1.35,
               handlelength=1.7, labelcolor=INK)
    fig.savefig(folder / "figure-4b.png")
    plt.close(fig)

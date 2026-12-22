"""复核 Agent-Reflex 初版图 4(b)。只读取本地 PDF 和可选的作者材料包。"""

import argparse
import csv
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pypdf import PdfReader
from pypdf.generic import ContentStream


METHODS = ("GRPO", "DAPO", "REINFORCE++", "NoisyAgent RL", "SEED", "ORPO")
STEPS = np.arange(101)
TOL = 1e-6  # 单位为百分点


def read_figure(path):
    """读出 6 组坐标，每组依次为粗线和 3 条细线，保留裁剪框外的点。"""
    pdf = PdfReader(path)
    figure = pdf.pages[8]["/Resources"]["/XObject"]["/Im8"]
    paths = []
    for point, op in ContentStream(figure, pdf).operations:
        if op == b"m":
            paths.append([])
        if op in (b"m", b"l"):
            paths[-1].append(tuple(map(float, point)))

    # 用初版图框的左下角和宽高把 PDF 坐标映射回训练步数和奖励。
    xy = np.array([p for p in paths if len(p) == 101])
    x = 390.5245833333 + 306.6666666667 * STEPS / 100
    if xy.shape != (24, 101, 2) or not np.allclose(xy[:, :, 0], x, atol=1e-6, rtol=0):
        raise ValueError("图 4(b) 的路径或横坐标不符，请使用 arXiv 2610.17953v1。")
    y = 62.5 + (xy[:, :, 1] - 34.1975) * 20 / 144.0576
    # PDF 先画完 18 条细线，再画 6 条粗线。
    return np.concatenate([y[18:, None, :], y[:18].reshape(6, 3, 101)], axis=1)


def offsets(curves):
    """同一步的细线减粗线，略去共同起点。"""
    return curves[:, 1:, 1:] - curves[:, :1, 1:]


def noise(seed):
    # 按图例顺序连续取数。每种方法的第 1 组用于粗线，余下 3 组用于细线。
    z = np.random.default_rng(seed).standard_normal((6, 4, 101))
    delta = z[:, 1:, 1:] * 1.35 * (1 - STEPS[1:] / 130)
    return z[:, 0], delta


def reconstruct(original, seed, coefficients=None):
    """按 SRI 的公式重绘全图。只在种子 7 上估计每条粗线的两个趋势系数。"""
    rough, delta = noise(seed)
    smooth = np.array([np.convolve(row, np.ones(5) / 5, mode="same") for row in rough])
    base = 64 + smooth * 1.6 * (1 - STEPS / 135)
    base[-1] += 0.65 * (1 - np.exp(-np.maximum(STEPS - 20, 0) / 25))
    base[:, 0] = 64
    trends = np.column_stack([1 - np.exp(-STEPS / 32), (STEPS / 100) ** 3])
    if coefficients is None:
        if seed != 7:
            raise ValueError("对照组需沿用种子 7 的系数。")
        coefficients = np.linalg.lstsq(trends, (original[:, 0] - base).T, rcond=None)[0]
    bold = base + (trends @ coefficients).T
    curves = np.repeat(bold[:, None, :], 4, axis=1)
    curves[:, 1:, 1:] += delta
    return curves, coefficients


def check_bundle(path):
    """只读压缩包中的 CSV，不解压或运行包内代码。"""
    member = "experiment_results_bundle/correction/data/training_scores_1_100_raw.csv"
    with ZipFile(path) as bundle, bundle.open(member) as stream:
        rows = list(csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig")))
    if [int(row["step"]) for row in rows] != list(range(1, 101)) or rows[-1]["ORPO_overall"]:
        raise ValueError("材料包的步数或缺失值已变，请重新核对共同区间。")
    print("作者更正材料 · 第 1–99 步总体训练奖励均值")
    for column in ("GRPO", "NoisyAgent_RL", "SEED", "ORPO_overall"):
        values = [float(row[column]) for row in rows[:99]]
        print(f"  {column}: {np.mean(values):.2%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="arXiv 2610.17953v1 的 PDF")
    parser.add_argument("--bundle", type=Path, help="作者公开的 experiment_results_bundle.zip")
    parser.add_argument("--figures", type=Path, help="将三张对照图写入指定目录，需 Matplotlib")
    parser.add_argument("--method", choices=METHODS, default="ORPO", help="对照图中的算法")
    parser.add_argument("--line", type=int, choices=(1, 2, 3), default=1, help="细线编号")
    args = parser.parse_args()
    original = read_figure(args.pdf)
    group = METHODS.index(args.method)
    print(f"{args.method} 第 {args.line} 条细线，第 5、6 步：{original[group, args.line, 5:7].round(2)}%")
    bold, *thin = original[group, :, 16]
    print(f"第 16 步细线 {np.round(thin, 2)}%，均值 {np.mean(thin):.2f}%，粗线 {bold:.2f}%")

    # 先做无需拟合的偏移量检验，再单独计算整张图的重建误差。
    observed = offsets(original)
    for seed in (7, 1):
        _, predicted = noise(seed)
        error = np.abs(observed - predicted)
        hits = error < TOL
        selected = hits[group, args.line - 1]
        print(f"种子 {seed} · 偏移吻合 {hits.sum()}/{hits.size}，选中细线 {selected.sum()}/100，"
              f"平均绝对误差 {error.mean():.8g} 个百分点")

    match, coefficients = reconstruct(original, 7)
    control, _ = reconstruct(original, 1, coefficients)
    for seed, curves in [(7, match), (1, control)]:
        maximum = np.abs(curves - original).max()
        print(f"种子 {seed} · 全图 {curves.size} 点最大绝对误差 {maximum:.8g} 个百分点，"
              f"选中细线第 6 步 {curves[group, args.line, 6]:.2f}%")
    if args.bundle:
        check_bundle(args.bundle)
    if args.figures:
        from figures import draw
        draw(args.figures, METHODS, group, args.line, original, match, control, TOL)


if __name__ == "__main__":
    main()

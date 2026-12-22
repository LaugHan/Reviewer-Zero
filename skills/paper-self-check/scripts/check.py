"""Read-only checks for the paper-self-check skill. Python 3.9+."""

import argparse
import csv
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from itertools import groupby
from math import ceil, floor
from pathlib import Path
import re


def number(text):
    """Bound precision so differences and sums are exact in the local context."""
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError("无法读取数值，请使用普通数字或科学计数法") from None
    if not value.is_finite() or not -100 <= value.as_tuple().exponent <= 100 or value.adjusted() > 100:
        raise ValueError("非有限数或超出支持精度")
    return value


def table(path, names):
    if len(set(names)) != len(names):
        raise ValueError("请指定互不重复的列")
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        header = next(reader, [])
        if not header or any(not h.strip() for h in header) or len(header) != len(set(header)):
            raise ValueError(f"{path.name} 需要非空、唯一的表头")
        for name in names:
            if name not in header:
                raise ValueError(f"{path.name} 找不到列 {name!r}")
        indices = [header.index(name) for name in names]
        for i, row in enumerate(reader, 2):
            if not row:
                row = [""] * len(header)
            if len(row) != len(header):
                raise ValueError(f"{path.name} 第 {i} 行的列数与表头不一致")
            yield i, [row[j].strip() for j in indices]


def numeric_rows(path, names):
    for i, row in table(path, names):
        values = []
        for name, text in zip(names, row):
            try:
                values.append(number(text) if text else None)
            except ValueError as exc:
                raise ValueError(f"{path.name} 第 {i} 行 {name} 列，{exc}") from None
        yield i, values


def indexed(path, key, value):
    data = {}
    for i, (identifier, text) in table(path, [key, value]):
        if not identifier or identifier in data:
            raise ValueError(f"{path.name} 第 {i} 行的 {key} 为空或重复，须先明确唯一键")
        try:
            data[identifier] = (i, number(text) if text else None)
        except ValueError as exc:
            raise ValueError(f"{path.name} 第 {i} 行 {value} 列，{exc}") from None
    if not data:
        raise ValueError(f"{path.name} 缺少数据行")
    return data


def compare(args):
    before = indexed(args.before, args.key, args.value)
    after = indexed(args.after, args.key, args.value)
    checked = changed = missing = 0
    lines = []
    for key in sorted(before.keys() | after.keys()):
        if key not in before:
            lines.append(f"仅在新版第 {after[key][0]} 行")
        elif key not in after:
            lines.append(f"仅在旧版第 {before[key][0]} 行")
        else:
            i, a = before[key]
            j, b = after[key]
            label = f"旧版第 {i} 行 → 新版第 {j} 行"
            if a is None or b is None:
                missing += 1
                lines.append(f"{label} 数值缺失，未比较")
            else:
                checked += 1
                if a != b:
                    changed += 1
                    lines.append(f"{label}　{a} → {b}，变化 {b - a}")
    summary = (f"01　按 {args.key} 对齐 {args.value}，可比 {checked} 条，变化 {changed} 条，"
               f"缺值 {missing} 条，单侧记录 {len(before.keys() ^ after.keys())} 条")
    return [summary, *lines, "核对版本、单位和筛选条件。"]


def offset(args):
    if args.min_run < 2:
        raise ValueError("连续长度至少为 2")
    checked = total = matches = 0

    def differences():
        nonlocal checked, total
        for i, (a, b) in numeric_rows(args.file, [args.left, args.right]):
            total += 1
            if a is None or b is None:
                yield i, None
            else:
                checked += 1
                yield i, a - b

    lines = []
    for diff, run in groupby(differences(), key=lambda pair: pair[1]):
        start = end = next(run)[0]
        for end, _ in run:
            pass
        count = end - start + 1
        if diff is None:
            lines.append(f"第 {start}–{end} 行缺值，连续段在此断开")
        elif count >= args.min_run:
            matches += 1
            lines.append(f"第 {start}–{end} 行，连续 {count} 行差值为 {diff}")
    if not checked:
        raise ValueError("没有两列数值都完整的记录")
    summary = (f"05　{args.left} − {args.right}，可比 {checked}/{total} 行，"
               f"连续至少 {args.min_run} 行差值相同的区段有 {matches} 段")
    return [summary, *lines, "按文件行序比较。请复核是否为派生列、单位转换或共用参照。"]


def mean(args):
    tolerance = number(args.tolerance)
    if tolerance < 0:
        raise ValueError("容差不能为负")
    lines = []
    n = len(args.runs)
    checked = missing = changed = 0
    for i, values in numeric_rows(args.file, [args.reported, *args.runs]):
        if None in values:
            missing += 1
            lines.append(f"第 {i} 行缺值，未复算")
            continue
        actual, *runs = values
        total = sum(runs)
        checked += 1
        if abs(total - n * actual) > tolerance * n:
            changed += 1
            lines.append(f"第 {i} 行，报告 {actual}，复算 {total}/{n} ≈ {total / n:.12g}")
    if not checked:
        raise ValueError("没有可按全部指定列复算的完整记录")
    summary = (f"11　{args.reported} 对照 {', '.join(args.runs)} 的等权均值，"
               f"复算 {checked} 行，超过绝对容差 {tolerance} 的有 {changed} 行，缺值 {missing} 行")
    return [summary, *lines, "若存在权重、平滑或筛选，请按图注另行复算。"]


def grim(args):
    if args.n <= 0 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", args.mean):
        raise ValueError("人数须为正整数，均值须保留原小数位（例如 2.50）")
    digits = len(args.mean.partition(".")[2])
    value = Fraction(number(args.mean))
    half = Fraction(1, 2 * 10**digits)
    lo, hi = ceil(args.n * (value - half)), floor(args.n * (value + half))
    if lo > hi:
        result = "给定精度下无可行整数总分"
    elif lo == hi:
        result = f"可行整数总分为 {lo}"
    else:
        result = f"可行整数总分范围为 {lo} 至 {hi}"
    return [f"12　{args.n} 人，均值 {args.mean}，{result}。",
            "每人贡献一个整数，等权，无缺项。舍入边界两端都保留，未限制量表上下界。"]


def image(args):
    try:
        from PIL import Image, ImageOps
        from PIL.Image import Transpose
    except ImportError:
        raise ValueError("图像检查需要 Pillow，请先安装 Pillow 9.1 或更新版本") from None

    def load(path):
        with Image.open(path) as source:
            if getattr(source, "n_frames", 1) != 1 or source.mode not in ("RGB", "RGBA", "L", "LA", "P"):
                raise ValueError("请提供单帧、8 位的展示图副本")
            return ImageOps.exif_transpose(source).convert("RGBA")

    left, right = load(args.first), load(args.second)
    target = right.tobytes()
    variants = [("原方向", None), ("水平翻转", Transpose.FLIP_LEFT_RIGHT),
                ("垂直翻转", Transpose.FLIP_TOP_BOTTOM), ("逆时针 90°", Transpose.ROTATE_90),
                ("旋转 180°", Transpose.ROTATE_180), ("顺时针 90°", Transpose.ROTATE_270),
                ("主对角线翻转", Transpose.TRANSPOSE), ("副对角线翻转", Transpose.TRANSVERSE)]
    matches = []
    for label, operation in variants:
        candidate = left if operation is None else left.transpose(operation)
        if candidate.size == right.size and candidate.tobytes() == target:
            matches.append(label)
    result = "整幅像素相同，第一张图的变换为 " + "、".join(matches) if matches else "未发现整幅像素完全相同"
    return [f"16　{left.size} 与 {right.size}，{result}。",
            "仅比对解码后的整幅 RGBA 像素。不能排除裁剪、局部复用或重新压缩，请核对采集记录和共用对照。"]


def main():
    parser = argparse.ArgumentParser(description="投稿前自查 · 只读本地文件。CSV 首行为表头，行号按记录计。")
    commands = parser.add_subparsers(required=True)

    def command(func, help_text):
        sub = commands.add_parser(func.__name__, help=help_text, description=help_text)
        sub.set_defaults(check=func)
        return sub

    sub = command(compare, "01　按唯一键比较两个 CSV 中的一列数值")
    sub.add_argument("before", type=Path)
    sub.add_argument("after", type=Path)
    sub.add_argument("key")
    sub.add_argument("value")

    sub = command(offset, "05　查 CSV 两列中的连续固定差值（左减右）")
    sub.add_argument("file", type=Path)
    sub.add_argument("left")
    sub.add_argument("right")
    sub.add_argument("--min-run", type=int, default=3, help="最短连续长度，默认 3")

    sub = command(mean, "11　逐行核对 CSV 中报告的等权平均数")
    sub.add_argument("file", type=Path)
    sub.add_argument("reported")
    sub.add_argument("runs", nargs="+")
    sub.add_argument("--tolerance", default="0", help="与原始数值同单位的绝对容差，默认 0")

    sub = command(grim, "12　检查整数评分是否可能产生所报均值")
    sub.add_argument("n", type=int)
    sub.add_argument("mean")

    sub = command(image, "16　检查两幅单面板展示图在旋转或翻转后是否像素完全相同")
    sub.add_argument("first", type=Path)
    sub.add_argument("second", type=Path)

    args = parser.parse_args()
    try:
        with localcontext() as ctx:
            ctx.prec = 240
            print("\n".join(args.check(args)))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

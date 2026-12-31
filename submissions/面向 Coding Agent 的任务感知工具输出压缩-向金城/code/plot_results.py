"""Render the report figures from archived rows without running pytest or a model."""

import argparse
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

from evidence import check_cart, check_pilot
from experiment import BUDGETS, CUES

INK = "#15264a"
MUTED = "#50637b"
TASK = "#087a73"
BASE = "#697cad"
READ = "#d55c28"
GRID = "#e0e7ee"


def setup():
    available = {f.name for f in font_manager.fontManager.ttflist}
    preferred = [
        "Microsoft YaHei",
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "PingFang SC",
        "SimHei",
    ]
    font = next((f for f in preferred if f in available), None)
    if not font:
        raise SystemExit("A Chinese font is required. Install Noto Sans CJK SC and retry.")
    mpl.rcParams.update(
        {
            "font.family": font,
            "font.size": 12,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": INK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.axisbelow": True,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
        }
    )


def headline(ax, title, note):
    ax.text(0, 1.35, title, transform=ax.transAxes, weight="bold", fontsize=17, va="top")
    ax.text(0, 1.19, note, transform=ax.transAxes, color=MUTED, fontsize=11, va="top")


def overview(dest, cart, pilot):
    fig, (left, right) = plt.subplots(1, 2, figsize=(13.5, 4.5))
    fig.subplots_adjust(left=0.095, right=0.967, bottom=0.195, top=0.72, wspace=0.40)
    for ax in (left, right):
        ax.grid(axis="x", color=GRID)
        ax.set_ylim(2.55, -0.55)
        ax.tick_params(axis="y", pad=10)
        ax.tick_params(axis="x", labelsize=10)
    headline(left, "首轮命中次数", "离线回放，每种提示各 18 次，首轮上限 80 个 token")
    left.set_yticks([0, 1, 2], ["唯一匹配", "两条同分", "没有匹配词"])
    left.set_xticks([0, 6, 12, 18])
    left.set_xlim(0, 20)
    for key, label, color, offset in [
        ("fixed", "按顺序", BASE, -0.17),
        ("task", "按任务", TASK, 0.17),
    ]:
        bars = left.barh(
            [k + offset for k in range(3)],
            [cart[f"{cue}_{key}"]["hits"] for cue in CUES],
            0.28,
            color=color,
            label=label,
        )
        left.bar_label(bars, padding=5, weight="bold", color=INK, fontsize=11)
    headline(right, "三次试修合计返回的日志 token", "每种策略各修复 3 个目标，均通过测试和额外检查")
    right.set_yticks([0, 1, 2], ["完整原文", "按顺序", "按任务"])
    right.set_xticks([0, 250, 500, 750])
    right.set_xlim(0, 845)
    for idx, key in enumerate(("raw", "fixed", "task")):
        first, read = pilot[key]["first"], pilot[key]["read"]
        right.barh(idx, first, 0.5, color=INK)
        if read:
            right.barh(idx, read, 0.5, left=first, color=READ)
            for x, count in [(first / 2, first), (first + read / 2, read)]:
                right.text(
                    x,
                    idx,
                    str(count),
                    color="white",
                    ha="center",
                    va="center",
                    fontsize=10,
                    weight="bold",
                )
        right.text(first + read + 14, idx, str(first + read), weight="bold", va="center")
    for ax, colors, labels in [
        (left, [BASE, TASK], ["按顺序", "按任务"]),
        (right, [INK, READ], ["首次日志", "回读原文"]),
    ]:
        ax.legend(
            [Patch(color=c) for c in colors],
            labels,
            loc="upper left",
            ncol=2,
            bbox_to_anchor=(0, -0.13),
            frameon=False,
            fontsize=11,
            handlelength=1.2,
        )
    fig.savefig(dest / "cart.png", dpi=140, facecolor="white")
    plt.close(fig)


def budget(dest, grid):
    pairs = [("fixed", "unique"), ("task", "unique"), ("task", "two"), ("task", "none")]
    values = {(r["policy"], r["cues"], int(r["cap"])): int(r["hits"]) for r in grid}
    matrix = [[values[method, cue, k] for k in BUDGETS] for method, cue in pairs]
    fig, ax = plt.subplots(figsize=(12, 4.5))
    fig.subplots_adjust(left=0.19, right=0.975, bottom=0.13, top=0.70)
    cmap = LinearSegmentedColormap.from_list("hits", ["#f0f4f8", "#9ed7ce", "#075d5a"])
    ax.imshow(matrix, cmap=cmap, aspect="auto", vmin=0, vmax=18)
    fig.text(0.035, 0.89, "首轮预算与命中次数", fontsize=17, weight="bold")
    fig.text(
        0.035,
        0.80,
        "每格共 18 次选择，列标题为首轮 token 上限。按顺序的结果与提示无关。",
        fontsize=11,
        color=MUTED,
    )
    ax.set_xticks(range(len(BUDGETS)), BUDGETS)
    ax.set_yticks(range(4), ["按顺序", "按任务 · 唯一匹配", "按任务 · 两条同分", "按任务 · 无匹配"])
    ax.tick_params(pad=10)
    for row, counts in enumerate(matrix):
        for col, n in enumerate(counts):
            ax.text(
                col,
                row,
                str(n),
                color="white" if n >= 14 else INK,
                ha="center",
                va="center",
                weight="bold",
            )
    for v in range(1, len(BUDGETS)):
        ax.axvline(v - 0.5, color="white", lw=2)
    for v in range(1, 4):
        ax.axhline(v - 0.5, color="white", lw=2)
    fig.savefig(dest / "budget.png", dpi=140, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    out = parser.parse_args().out
    setup()
    cart, grid = check_cart()
    pilot = check_pilot()
    out.mkdir(exist_ok=False, parents=True)
    overview(out, cart, pilot)
    budget(out, grid)

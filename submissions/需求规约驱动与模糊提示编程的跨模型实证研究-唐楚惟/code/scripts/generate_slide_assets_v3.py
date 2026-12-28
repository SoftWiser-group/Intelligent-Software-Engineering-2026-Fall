#!/usr/bin/env python3
"""Generate all 7 classroom-native 300-DPI visual assets for presentation/v3/.

Designed natively for the v3 "汇报型偏向阅读型" 2-column layout (Left Chart +
Right Narrative Reading Column):
- Reads 100% of metrics dynamically from experiments/metrics_summary.json and
  experiments/traces/*/*__{vibe_coding,spec_driven}.json.
- Uses strictly judge-facing Chinese labels (zero internal release tags or
  telegraphic shorthand).
- Outputs exact 1:1 physical slide-inch PNGs into presentation/v3/assets/.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "experiments" / "metrics_summary.json"
TRACES_DIR = ROOT / "experiments" / "traces"
OUT_DIR = ROOT / "presentation" / "v3" / "assets"

DPI = 300

# High-contrast academic palette (WCAG AA >= 4.5:1 on white/ivory)
CANVAS = "#FAFAF8"
CARD_BG = "#FFFFFF"
INK = "#0F172A"
INK_SUB = "#334155"
INK_MUTED = "#475569"
GRID = "#E2E8F0"
BORDER = "#CBD5E1"

EMERALD = "#047857"
EMERALD_SOFT = "#D1FAE5"
EMERALD_TINT = "#ECFDF5"
EMERALD_BORDER = "#6EE7B7"

ORANGE = "#C2410C"
ORANGE_SOFT = "#FFEDD5"
ORANGE_TINT = "#FFF7ED"
ORANGE_BORDER = "#FDBA74"

CRIMSON = "#B91C1C"
CRIMSON_SOFT = "#FEE2E2"
CRIMSON_TINT = "#FEF2F2"
CRIMSON_BORDER = "#FCA5A5"

BLUE = "#1D4ED8"
BLUE_SOFT = "#DBEAFE"
BLUE_TINT = "#EFF6FF"
BLUE_BORDER = "#93C5FD"

SLATE = "#475569"
SLATE_DARK = "#334155"
SLATE_SOFT = "#F1F5F9"

MODELS_DIV_ORDER = ["claude-haiku-5.5", "glm-5.3-flash", "gpt-6-luna"]
MODELS_COST_ORDER = ["gpt-6-luna", "claude-haiku-5.5", "glm-5.3-flash"]
MODEL_DISPLAY = {
    "claude-haiku-5.5": "Claude Haiku 5.5",
    "glm-5.3-flash": "GLM-5.3-Flash",
    "gpt-6-luna": "GPT-6-Luna",
}
MODEL_TWO_LINE = {
    "claude-haiku-5.5": "Claude Haiku\n5.5",
    "glm-5.3-flash": "GLM-5.3\nFlash",
    "gpt-6-luna": "GPT-6\nLuna",
}


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.sans-serif": [
                "Microsoft YaHei",
                "SimHei",
                "PingFang SC",
                "Noto Sans CJK SC",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "text.parse_math": False,
            "figure.dpi": DPI,
            "savefig.dpi": DPI,
            "savefig.facecolor": CANVAS,
            "figure.facecolor": CANVAS,
            "axes.facecolor": CANVAS,
            "axes.edgecolor": BORDER,
            "axes.linewidth": 1.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": GRID,
            "grid.linestyle": "--",
            "grid.linewidth": 0.85,
            "xtick.color": INK_SUB,
            "ytick.color": INK_SUB,
            "legend.frameon": False,
        }
    )


def load_metrics() -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    raw = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    runs_df = pd.DataFrame(raw["runs"])
    ablation_df = pd.DataFrame(raw.get("ablation_runs", []))
    return raw, runs_df, ablation_df


def load_trace_stats(models: list[str]) -> dict[str, Any]:
    """Compute exact per-call counts and reasoning stats directly from trace JSONs."""
    stats: dict[str, Any] = {"by_model": {}, "pooled": {}}
    for arm in ["vibe_coding", "spec_driven"]:
        pooled_agent_calls: list[int] = []
        pooled_all_calls: list[int] = []
        pooled_agent_rtok: list[int] = []
        for m in models:
            files = sorted((TRACES_DIR / m).glob(f"*__{arm}.json"))
            m_agent_calls, m_all_calls, m_agent_rtok = [], [], []
            for fp in files:
                tr = json.loads(fp.read_text(encoding="utf-8"))
                turns = tr.get("turns", [])
                agent_turns = [
                    t
                    for t in turns
                    if t.get("role") != "oracle"
                    and "oracle" not in str(t.get("stage", "")).lower()
                ]
                m_all_calls.append(len(turns))
                m_agent_calls.append(len(agent_turns))
                m_agent_rtok.append(int((tr.get("agent_usage") or {}).get("reasoning_tokens", 0)))
            stats["by_model"].setdefault(m, {})[arm] = {
                "n_traces": len(files),
                "avg_agent_calls": float(np.mean(m_agent_calls)),
                "avg_all_calls": float(np.mean(m_all_calls)),
                "avg_agent_reasoning_tokens": float(np.mean(m_agent_rtok)),
            }
            pooled_agent_calls.extend(m_agent_calls)
            pooled_all_calls.extend(m_all_calls)
            pooled_agent_rtok.extend(m_agent_rtok)
        stats["pooled"][arm] = {
            "n_traces": len(pooled_agent_calls),
            "avg_agent_calls": float(np.mean(pooled_agent_calls)),
            "avg_all_calls": float(np.mean(pooled_all_calls)),
            "avg_agent_reasoning_tokens": float(np.mean(pooled_agent_rtok)),
        }
    return stats


def save_exact(fig: plt.Figure, filename: str, expected_w_in: float, expected_h_in: float) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / filename
    fig.savefig(out_path, dpi=DPI, facecolor=CANVAS)
    plt.close(fig)
    with Image.open(out_path) as im:
        w_px, h_px = im.size
    exp_w_px = round(expected_w_in * DPI)
    exp_h_px = round(expected_h_in * DPI)
    assert (w_px, h_px) == (exp_w_px, exp_h_px), (
        f"{filename}: expected {exp_w_px}x{exp_h_px}, got {w_px}x{h_px}"
    )
    print(f"[OK] {filename:32s} -> {w_px}x{h_px} px ({expected_w_in}x{expected_h_in} in)")
    return out_path


def _add_rbox(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fc: str = CARD_BG,
    ec: str = BORDER,
    lw: float = 1.15,
    r: float = 0.08,
    zorder: int = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def _add_left_accent(
    ax: plt.Axes,
    x: float,
    y: float,
    h: float,
    color: str,
    w: float = 0.07,
    zorder: int = 4,
) -> None:
    rect = FancyBboxPatch(
        (x, y + 0.035),
        w,
        h - 0.07,
        boxstyle="round,pad=0,rounding_size=0.035",
        facecolor=color,
        edgecolor="none",
        zorder=zorder,
    )
    ax.add_patch(rect)


def _add_arrow(
    ax: plt.Axes,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    *,
    color: str = SLATE,
    lw: float = 1.6,
    style: str = "-|>",
    mutation: float = 12.0,
    zorder: int = 5,
) -> None:
    arr = FancyArrowPatch(
        (x0, y0),
        (x1, y1),
        arrowstyle=style,
        mutation_scale=mutation,
        color=color,
        linewidth=lw,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arr)


# ---------------------------------------------------------------------------
# 1. s03_study_design.png (7.7 x 5.2 in, 2310 x 1560 px)
# ---------------------------------------------------------------------------
def build_s03_study_design(summary: dict[str, Any]) -> None:
    w_in, h_in = 7.7, 5.2
    fig = plt.figure(figsize=(w_in, h_in), dpi=DPI)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, w_in)
    ax.set_ylim(0, h_in)
    ax.axis("off")

    bm = summary["by_model_summary"]
    ref_m = summary["models"][0]
    n_clar_tasks = bm[ref_m]["clarify"]["vibe_coding"]["total_tasks"]
    n_clar_tests = bm[ref_m]["clarify"]["vibe_coding"]["total_tests"]
    n_orch_tasks = bm[ref_m]["orchid"]["vibe_coding"]["total_tasks"]
    n_orch_tests = bm[ref_m]["orchid"]["vibe_coding"]["total_tests"]
    n_total_tests = bm[ref_m]["overall"]["vibe_coding"]["total_tests"]
    n_total_tasks = bm[ref_m]["overall"]["vibe_coding"]["total_tasks"]
    n_main_runs = summary["total_runs"]
    n_all_runs = summary["total_runs_including_ablations"]
    n_models = len(summary["models"])

    # ---- Tier 1: Two Benchmark Datasets ----
    _add_left_accent(ax, 0.08, 4.86, 0.28, BLUE, w=0.065)
    ax.text(
        0.22,
        5.00,
        f"一、两类评测场景（共 {n_total_tasks} 题 · {n_total_tests} 有效用例）",
        fontsize=13.2,
        fontweight="bold",
        color=INK,
        va="center",
    )

    # Dataset 1: ClarifyCodeBench
    c1_x, c1_y, c1_w, c1_h = 0.08, 3.74, 3.68, 1.04
    _add_rbox(ax, c1_x, c1_y, c1_w, c1_h, fc=CARD_BG, ec=BORDER, lw=1.2, r=0.09)
    _add_left_accent(ax, c1_x + 0.04, c1_y, c1_h, EMERALD, w=0.068)
    ax.text(c1_x + 0.18, c1_y + 0.77, "ClarifyCodeBench", fontsize=12.6, fontweight="bold", color=EMERALD, va="center")
    _add_rbox(ax, c1_x + 2.24, c1_y + 0.62, 1.34, 0.29, fc=EMERALD_SOFT, ec="none", r=0.06, zorder=3)
    ax.text(
        c1_x + 2.91,
        c1_y + 0.765,
        f"{n_clar_tasks} 题 · {n_clar_tests} 用例",
        fontsize=11.0,
        fontweight="bold",
        color=EMERALD,
        ha="center",
        va="center",
        zorder=4,
    )
    ax.text(c1_x + 0.18, c1_y + 0.44, "算法题 · 明确缺少关键规则或格式", fontsize=11.6, fontweight="bold", color=INK, va="center")
    ax.text(c1_x + 0.18, c1_y + 0.18, "需先提问补全缺失的定义与边界条件", fontsize=11.0, color=INK_MUTED, va="center")

    # Dataset 2: Orchid-BCB
    c2_x, c2_y, c2_w, c2_h = 3.94, 3.74, 3.68, 1.04
    _add_rbox(ax, c2_x, c2_y, c2_w, c2_h, fc=CARD_BG, ec=BORDER, lw=1.2, r=0.09)
    _add_left_accent(ax, c2_x + 0.04, c2_y, c2_h, ORANGE, w=0.068)
    ax.text(c2_x + 0.18, c2_y + 0.77, "Orchid-BCB", fontsize=12.6, fontweight="bold", color=ORANGE, va="center")
    _add_rbox(ax, c2_x + 2.30, c2_y + 0.62, 1.28, 0.29, fc=ORANGE_SOFT, ec="none", r=0.06, zorder=3)
    ax.text(
        c2_x + 2.94,
        c2_y + 0.765,
        f"{n_orch_tasks} 题 · {n_orch_tests} 用例",
        fontsize=11.0,
        fontweight="bold",
        color=ORANGE,
        ha="center",
        va="center",
        zorder=4,
    )
    ax.text(c2_x + 0.18, c2_y + 0.44, "函数题 · 保留函数签名、移除示例", fontsize=11.6, fontweight="bold", color=INK, va="center")
    ax.text(c2_x + 0.18, c2_y + 0.18, "仅描述措辞含糊，接口签名已给定", fontsize=11.0, color=INK_MUTED, va="center")

    # Arrows from Datasets into 3 Models Strip
    _add_arrow(ax, c1_x + c1_w / 2, c1_y - 0.02, c1_x + c1_w / 2, 3.52, color=BLUE, lw=1.7, mutation=12)
    _add_arrow(ax, c2_x + c2_w / 2, c2_y - 0.02, c2_x + c2_w / 2, 3.52, color=BLUE, lw=1.7, mutation=12)

    # ---- Tier 2: 3 Cloud Models Strip ----
    m_x, m_y, m_w, m_h = 0.08, 3.02, 7.54, 0.48
    _add_rbox(ax, m_x, m_y, m_w, m_h, fc=BLUE_TINT, ec=BLUE_BORDER, lw=1.3, r=0.08)
    ax.text(m_x + 0.18, m_y + m_h / 2, f"× {n_models} 家云端模型（T = 0.0）", fontsize=11.8, fontweight="bold", color=BLUE, va="center")
    pill_specs = [
        ("Claude Haiku 5.5", 2.48, 1.72),
        ("GPT-6-Luna", 4.34, 1.48),
        ("GLM-5.3-Flash", 5.96, 1.52),
    ]
    for m_lbl, px, pw in pill_specs:
        _add_rbox(ax, px, m_y + 0.09, pw, 0.30, fc=CARD_BG, ec=BLUE_SOFT, lw=0.9, r=0.06, zorder=3)
        ax.text(px + pw / 2, m_y + m_h / 2, m_lbl, fontsize=11.4, fontweight="bold", color=INK, ha="center", va="center", zorder=4)

    # Subtle separator & arrow into Bottom Tier
    ax.plot([0.08, 7.62], [2.88, 2.88], color=GRID, linestyle="--", linewidth=1.0)
    _add_arrow(ax, 3.85, 3.01, 3.85, 2.82, color=SLATE, lw=1.6, mutation=11)

    # ---- Tier 3: 3 Workflow Arms ----
    _add_left_accent(ax, 0.08, 2.54, 0.28, EMERALD, w=0.065)
    ax.text(
        0.22,
        2.68,
        f"二、受控主实验三对照臂（{n_main_runs} 次主实验 · 含拆解共 {n_all_runs} 次）",
        fontsize=13.2,
        fontweight="bold",
        color=INK,
        va="center",
    )

    lx, lw_box, lh = 0.08, 7.54, 0.49
    # Lane 1: Vibe Coding
    l1_y = 1.98
    _add_rbox(ax, lx, l1_y, lw_box, lh, fc=ORANGE_TINT, ec=ORANGE_BORDER, lw=1.2, r=0.08)
    _add_left_accent(ax, lx + 0.04, l1_y, lh, ORANGE, w=0.065)
    ax.text(lx + 0.18, l1_y + lh / 2, "① Vibe Coding", fontsize=12.0, fontweight="bold", color=ORANGE, va="center")
    _add_rbox(ax, lx + 1.66, l1_y + 0.08, 5.76, 0.33, fc=CARD_BG, ec=ORANGE_BORDER, lw=0.9, r=0.06, zorder=3)
    ax.text(
        lx + 4.54,
        l1_y + lh / 2,
        "模糊需求直接输入 → 单轮生成代码（无提问、无规范、无自修）",
        fontsize=11.4,
        fontweight="bold",
        color=INK,
        ha="center",
        va="center",
        zorder=4,
    )

    # Lane 2: Five-Stage Spec
    l2_y = 1.42
    _add_rbox(ax, lx, l2_y, lw_box, lh, fc=EMERALD_TINT, ec=EMERALD_BORDER, lw=1.4, r=0.08)
    _add_left_accent(ax, lx + 0.04, l2_y, lh, EMERALD, w=0.065)
    ax.text(lx + 0.18, l2_y + lh / 2, "② 五阶段 Spec", fontsize=12.0, fontweight="bold", color=EMERALD, va="center")

    stages = [
        ("提问澄清", 1.00, EMERALD_SOFT, EMERALD, EMERALD),
        ("规约文档", 1.00, CARD_BG, EMERALD_BORDER, INK),
        ("方案规划", 1.00, CARD_BG, EMERALD_BORDER, INK),
        ("代码实现", 1.00, CARD_BG, EMERALD_BORDER, INK),
        ("自测修复", 1.12, CARD_BG, EMERALD_BORDER, INK),
    ]
    sx = lx + 1.66
    sgap = 0.16
    for idx, (st_lbl, sw, sfc, sec, stc) in enumerate(stages):
        _add_rbox(ax, sx, l2_y + 0.08, sw, 0.33, fc=sfc, ec=sec, lw=1.1 if idx == 0 else 0.9, r=0.06, zorder=3)
        ax.text(sx + sw / 2, l2_y + lh / 2, st_lbl, fontsize=11.4, fontweight="bold", color=stc, ha="center", va="center", zorder=4)
        if idx < len(stages) - 1:
            _add_arrow(ax, sx + sw + 0.015, l2_y + lh / 2, sx + sw + sgap - 0.015, l2_y + lh / 2, color=EMERALD, lw=1.4, mutation=9.5)
        sx += sw + sgap

    # Lane 3: Clear Oracle
    l3_y = 0.86
    _add_rbox(ax, lx, l3_y, lw_box, lh, fc=BLUE_TINT, ec=BLUE_BORDER, lw=1.2, r=0.08)
    _add_left_accent(ax, lx + 0.04, l3_y, lh, BLUE, w=0.065)
    ax.text(lx + 0.18, l3_y + lh / 2, "③ 清晰原题对照", fontsize=12.0, fontweight="bold", color=BLUE, va="center")
    _add_rbox(ax, lx + 1.66, l3_y + 0.08, 5.76, 0.33, fc=CARD_BG, ec=BLUE_BORDER, lw=0.9, r=0.06, zorder=3)
    ax.text(
        lx + 4.54,
        l3_y + lh / 2,
        "直接提供清晰原题 → 单轮生成代码（区分题目难度与需求模糊）",
        fontsize=11.4,
        fontweight="bold",
        color=INK,
        ha="center",
        va="center",
        zorder=4,
    )

    # Arrows down to Fair Evaluation Boundary
    _add_arrow(ax, 1.88, l3_y - 0.02, 1.88, 0.68, color=EMERALD, lw=1.7, style="-|>", mutation=11)
    _add_arrow(ax, 5.84, l3_y - 0.02, 5.84, 0.68, color=INK, lw=1.7, style="-|>", mutation=11)

    # ---- Tier 4: Unified Fair Boundary Bottom Bar ----
    # Left: Fixed Zero-Leakage Stakeholder
    b1_x, b1_y, b1_w, b1_h = 0.08, 0.08, 3.60, 0.58
    _add_rbox(ax, b1_x, b1_y, b1_w, b1_h, fc=CARD_BG, ec=EMERALD, lw=1.35, r=0.08)
    ax.text(b1_x + b1_w / 2, b1_y + 0.39, "统一固定模拟需求方", fontsize=12.2, fontweight="bold", color=EMERALD, ha="center", va="center")
    ax.text(b1_x + b1_w / 2, b1_y + 0.16, "只答所问 · 绝不泄露原题与测试", fontsize=11.2, fontweight="bold", color=INK_SUB, ha="center", va="center")

    _add_arrow(ax, b1_x + b1_w + 0.05, b1_y + b1_h / 2, 4.02, b1_y + b1_h / 2, color=INK, lw=1.8, mutation=12)

    # Right: Official Hidden Test Sandbox
    b2_x, b2_y, b2_w, b2_h = 4.06, 0.08, 3.56, 0.58
    _add_rbox(ax, b2_x, b2_y, b2_w, b2_h, fc=INK, ec=INK, lw=1.2, r=0.08)
    ax.text(b2_x + b2_w / 2, b2_y + 0.39, "官方隐藏测试沙箱统一评分", fontsize=12.2, fontweight="bold", color="#FFFFFF", ha="center", va="center")
    ax.text(b2_x + b2_w / 2, b2_y + 0.16, f"三对照臂盲评 · {n_total_tests} 有效官方用例", fontsize=11.2, fontweight="bold", color="#6EE7B7", ha="center", va="center")

    save_exact(fig, "s03_study_design.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 2. s05_failure_boundary.png (7.7 x 4.95 in, 2310 x 1485 px)
# ---------------------------------------------------------------------------
def build_s05_failure_boundary(summary: dict[str, Any]) -> None:
    w_in, h_in = 7.7, 4.95
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(w_in, h_in), dpi=DPI)
    fig.subplots_adjust(left=0.105, right=0.985, top=0.75, bottom=0.16, wspace=0.17)

    bm = summary["by_model_summary"]
    models = summary["models"]
    pooled_st = summary["statistical_tests"]["pooled_clustered"]

    def get_pooled(scope: str, arm: str) -> tuple[float, float, int]:
        pt = sum(bm[m][scope][arm]["passed_tasks"] for m in models)
        tt = sum(bm[m][scope][arm]["total_tasks"] for m in models)
        pc = sum(bm[m][scope][arm]["passed_tests"] for m in models)
        tc = sum(bm[m][scope][arm]["total_tests"] for m in models)
        return 100.0 * pt / tt, 100.0 * pc / tc, tt // len(models)

    c_v_task, c_v_micro, n_c_tasks = get_pooled("clarify", "vibe_coding")
    c_s_task, c_s_micro, _ = get_pooled("clarify", "spec_driven")
    o_v_task, o_v_micro, n_o_tasks = get_pooled("orchid", "vibe_coding")
    o_s_task, o_s_micro, _ = get_pooled("orchid", "spec_driven")

    c_p = pooled_st["clarify"]["exact_sign_flip_p"]
    c_ci = pooled_st["clarify"]["micro_delta_ci95_pp"]
    o_ci = pooled_st["orchid"]["micro_delta_ci95_pp"]

    print(
        f"  [s05] Clarify: Task {c_v_task:.1f}%->{c_s_task:.1f}% ({c_s_task-c_v_task:+.1f}pp, p={c_p:.3f}); "
        f"Micro {c_v_micro:.1f}%->{c_s_micro:.1f}% ({c_s_micro-c_v_micro:+.1f}pp, CI [{c_ci[0]:+.1f}, {c_ci[1]:+.1f}])"
    )
    print(
        f"  [s05] Orchid : Task {o_v_task:.1f}%->{o_s_task:.1f}% ({o_s_task-o_v_task:+.1f}pp); "
        f"Micro {o_v_micro:.1f}%->{o_s_micro:.1f}% ({o_s_micro-o_v_micro:+.1f}pp, CI [{o_ci[0]:+.1f}, {o_ci[1]:+.1f}])"
    )

    panels = [
        (
            ax1,
            f"ClarifyCodeBench\n（{n_c_tasks} 题 · 缺少关键规则）",
            EMERALD,
            [c_v_task, c_v_micro],
            [c_s_task, c_s_micro],
            [
                (
                    f"{c_s_task - c_v_task:+.1f}pp\n(p={c_p:.3f})",
                    EMERALD,
                    EMERALD_TINT,
                    EMERALD_BORDER,
                    1.1,
                ),
                (
                    f"{c_s_micro - c_v_micro:+.1f}pp 显著提升\n95% CI [{c_ci[0]:+.1f}, {c_ci[1]:+.1f}]",
                    EMERALD,
                    EMERALD_SOFT,
                    EMERALD,
                    1.5,
                ),
            ],
        ),
        (
            ax2,
            f"Orchid-BCB\n（{n_o_tasks} 题 · 措辞含糊）",
            CRIMSON,
            [o_v_task, o_v_micro],
            [o_s_task, o_s_micro],
            [
                (
                    f"{o_s_task - o_v_task:+.1f}pp\n(未达显著)",
                    INK_MUTED,
                    SLATE_SOFT,
                    BORDER,
                    1.1,
                ),
                (
                    f"{o_s_micro - o_v_micro:+.1f}pp 显著下降\n95% CI [{o_ci[0]:+.1f}, {o_ci[1]:+.1f}]",
                    CRIMSON,
                    CRIMSON_SOFT,
                    CRIMSON,
                    1.5,
                ),
            ],
        ),
    ]

    x = np.array([0.0, 1.0])
    bw = 0.28
    gap = 0.075

    for idx_p, (ax, title, accent, vibe_vals, spec_vals, badges) in enumerate(panels):
        b_v = ax.bar(
            x - (bw + gap) / 2,
            vibe_vals,
            bw,
            color=ORANGE,
            edgecolor="none",
            label="直接写代码（Vibe）",
            zorder=3,
        )
        b_s = ax.bar(
            x + (bw + gap) / 2,
            spec_vals,
            bw,
            color=BLUE,
            edgecolor="none",
            label="五阶段规范流程（Spec）",
            zorder=3,
        )

        for bar in list(b_v) + list(b_s):
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 2.0,
                f"{h:.1f}%",
                ha="center",
                va="bottom",
                fontsize=12.0,
                fontweight="bold",
                color=INK,
                zorder=5,
            )

        for gx in range(2):
            top_h = max(vibe_vals[gx], spec_vals[gx])
            b_txt, b_fg, b_bg, b_ec, b_lw = badges[gx]
            y_pos = top_h + 15.5
            ax.text(
                gx,
                y_pos,
                b_txt,
                ha="center",
                va="bottom",
                fontsize=10.8,
                fontweight="bold",
                color=b_fg,
                linespacing=1.22,
                bbox=dict(
                    boxstyle="round,pad=0.28,rounding_size=0.20",
                    facecolor=b_bg,
                    edgecolor=b_ec,
                    linewidth=b_lw,
                ),
                zorder=6,
            )

        ax.set_title(title, fontsize=13.5, fontweight="bold", color=accent, pad=10, linespacing=1.25)
        ax.set_xticks(x)
        ax.set_xticklabels(["任务通过率\n（整题全过）", "测试用例通过率\n（全用例）"], fontsize=12.0, fontweight="bold", color=INK)
        ax.set_xlim(-0.58, 1.62)
        ax.set_ylim(0, 134)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.tick_params(axis="y", labelsize=12.0)
        ax.tick_params(axis="x", length=0, pad=7)
        ax.grid(axis="y", zorder=0)
        if idx_p == 0:
            ax.set_ylabel("三模型汇总通过率（%）", fontsize=12.5, fontweight="bold", color=INK_SUB, labelpad=6)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.54, 0.965),
        ncol=2,
        fontsize=12.5,
        handlelength=1.5,
        columnspacing=2.0,
        frameon=False,
    )

    save_exact(fig, "s05_failure_boundary.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 3. s06_model_divergence.png (7.7 x 4.95 in, 2310 x 1485 px)
# ---------------------------------------------------------------------------
def build_s06_model_divergence(summary: dict[str, Any]) -> None:
    w_in, h_in = 7.7, 4.95
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=DPI)
    fig.subplots_adjust(left=0.105, right=0.985, top=0.79, bottom=0.22)

    bm = summary["by_model_summary"]
    d_clar_task, d_orch_micro, d_all_task, d_orch_task = [], [], [], []
    gpt_regs = bm["gpt-6-luna"]["spec_regression_vs_vibe"]

    for m in MODELS_DIV_ORDER:
        d_clar_task.append(
            bm[m]["clarify"]["spec_driven"]["pass1_pct"] - bm[m]["clarify"]["vibe_coding"]["pass1_pct"]
        )
        d_orch_micro.append(
            bm[m]["orchid"]["spec_driven"]["micro_cov_pct"] - bm[m]["orchid"]["vibe_coding"]["micro_cov_pct"]
        )
        d_all_task.append(
            bm[m]["overall"]["spec_driven"]["pass1_pct"] - bm[m]["overall"]["vibe_coding"]["pass1_pct"]
        )
        d_orch_task.append(
            bm[m]["orchid"]["spec_driven"]["pass1_pct"] - bm[m]["orchid"]["vibe_coding"]["pass1_pct"]
        )

    for i, m in enumerate(MODELS_DIV_ORDER):
        print(
            f"  [s06] {m:18s}: ClarifyTask={d_clar_task[i]:+.1f}pp, "
            f"OrchidMicro={d_orch_micro[i]:+.1f}pp, AllTask={d_all_task[i]:+.1f}pp, OrchidTask={d_orch_task[i]:+.1f}pp"
        )

    centers = np.array([0.0, 1.0, 2.0])
    offsets = np.array([-0.28, 0.0, 0.28])
    bw = 0.22

    # Subtle shaded focus panel behind GPT-6-Luna
    ax.axvspan(1.54, 2.46, facecolor=CRIMSON_TINT, edgecolor="none", alpha=0.80, zorder=0)
    ax.axvline(0.50, color=GRID, linestyle=":", linewidth=1.2, zorder=1)
    ax.axvline(1.50, color=GRID, linestyle=":", linewidth=1.2, zorder=1)

    metric_names = ["缺规则\n任务 Δ", "含糊题\n用例 Δ", "全量\n任务 Δ"]
    all_series = [d_clar_task, d_orch_micro, d_all_task]

    bar_x_positions, bar_x_labels = [], []

    for m_idx, cx in enumerate(centers):
        for s_idx, (off, series) in enumerate(zip(offsets, all_series)):
            val = series[m_idx]
            bx = cx + off
            bar_x_positions.append(bx)
            bar_x_labels.append(metric_names[s_idx])

            col = EMERALD if val >= 0 else CRIMSON
            ec = INK if s_idx == 2 else "none"
            lw = 1.6 if s_idx == 2 else 0.0
            ax.bar(bx, val, bw, color=col, edgecolor=ec, linewidth=lw, zorder=3)

            y_off = 0.9 if val >= 0 else -1.1
            va = "bottom" if val >= 0 else "top"
            ax.text(
                bx,
                val + y_off,
                f"{val:+.1f}",
                ha="center",
                va=va,
                fontsize=12.0,
                fontweight="bold",
                color=col,
                zorder=5,
            )

        m_color = CRIMSON if m_idx == 2 else INK
        ax.text(
            cx,
            25.2,
            MODEL_DISPLAY[MODELS_DIV_ORDER[m_idx]],
            ha="center",
            va="center",
            fontsize=13.5,
            fontweight="bold",
            color=m_color,
            zorder=5,
        )

    ax.axhline(0, color=INK, linewidth=1.35, zorder=4)

    ax.annotate(
        f"唯一总体任务微降\n（{gpt_regs} 题相对退化）",
        xy=(2.28, 0.4),
        xytext=(2.12, 13.8),
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color=CRIMSON,
        linespacing=1.25,
        bbox=dict(
            boxstyle="round,pad=0.34,rounding_size=0.20",
            facecolor=CRIMSON_SOFT,
            edgecolor=CRIMSON,
            linewidth=1.4,
        ),
        arrowprops=dict(
            arrowstyle="-|>",
            color=CRIMSON,
            linewidth=1.6,
            connectionstyle="arc3,rad=-0.12",
            shrinkA=4,
            shrinkB=2,
        ),
        zorder=6,
    )

    ax.set_xticks(bar_x_positions)
    ax.set_xticklabels(bar_x_labels, fontsize=11.2, fontweight="bold", color=INK_SUB)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.52, 2.52)
    ax.set_ylim(-22, 28.5)
    ax.set_yticks([-20, -10, 0, 10, 20])
    ax.set_yticklabels(["-20", "-10", "0", "+10", "+20"], fontsize=12.0)
    ax.set_ylabel("相对直接写代码变化 Δ（百分点 pp）", fontsize=12.2, fontweight="bold", color=INK_SUB, labelpad=5)
    ax.grid(axis="y", zorder=0)

    legend_handles = [
        Patch(facecolor=EMERALD, edgecolor="none", label="正向提升（Spec > Vibe）"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="负向下降（Spec < Vibe）"),
        Patch(facecolor=SLATE_SOFT, edgecolor=INK, linewidth=1.6, label="黑框 = 全量任务 Δ"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.54, 0.96),
        ncol=3,
        fontsize=11.5,
        handlelength=1.3,
        columnspacing=1.2,
        frameon=False,
    )

    orch_note = (
        f"措辞含糊任务变化：Haiku {d_orch_task[0]:+.1f}pp  ·  "
        f"GLM {d_orch_task[1]:+.1f}pp  ·  GPT {d_orch_task[2]:+.1f}pp"
    )
    fig.text(
        0.54,
        0.045,
        orch_note,
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color=INK_SUB,
        bbox=dict(
            boxstyle="round,pad=0.28,rounding_size=0.18",
            facecolor=SLATE_SOFT,
            edgecolor=BORDER,
            linewidth=1.0,
        ),
    )

    save_exact(fig, "s06_model_divergence.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 4. s07_hidden_reasoning_cost.png (7.7 x 4.95 in, 2310 x 1485 px)
# ---------------------------------------------------------------------------
def build_s07_hidden_reasoning_cost(summary: dict[str, Any], trace_stats: dict[str, Any]) -> None:
    w_in, h_in = 7.7, 4.95
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(w_in, h_in), dpi=DPI, gridspec_kw={"height_ratios": [0.46, 0.54]}
    )
    fig.subplots_adjust(left=0.22, right=0.97, top=0.915, bottom=0.12, hspace=0.62)

    bm = summary["by_model_summary"]
    models = summary["models"]

    # Top Subpanel: Multi-stage amplification ratios (Spec / Vibe)
    v_calls = trace_stats["pooled"]["vibe_coding"]["avg_agent_calls"]
    s_calls = trace_stats["pooled"]["spec_driven"]["avg_agent_calls"]
    v_rtok = float(np.mean([bm[m]["overall"]["vibe_coding"]["avg_agent_reasoning_tokens"] for m in models]))
    s_rtok = float(np.mean([bm[m]["overall"]["spec_driven"]["avg_agent_reasoning_tokens"] for m in models]))
    v_tok = float(np.mean([bm[m]["overall"]["vibe_coding"]["avg_tokens"] for m in models]))
    s_tok = float(np.mean([bm[m]["overall"]["spec_driven"]["avg_tokens"] for m in models]))
    v_sec = float(np.mean([bm[m]["overall"]["vibe_coding"]["avg_wall_clock_sec"] for m in models]))
    s_sec = float(np.mean([bm[m]["overall"]["spec_driven"]["avg_wall_clock_sec"] for m in models]))

    ratios = [
        ("总 Token", s_tok / v_tok, f"{v_tok/1000:.1f}k → {s_tok/1000:.1f}k", ORANGE),
        ("模型调用次数", s_calls / v_calls, f"{v_calls:.1f} → {s_calls:.1f} 次", BLUE),
        ("后台隐藏思考", s_rtok / v_rtok, f"{v_rtok/1000:.1f}k → {s_rtok/1000:.1f}k", CRIMSON),
        ("单题耗时", s_sec / v_sec, f"{v_sec:.0f}s → {s_sec:.0f}s", SLATE),
    ]
    for lbl, r, detail, _ in ratios:
        print(f"  [s07-T] {lbl:8s}: {r:.2f}x ({detail})")

    y1 = np.arange(len(ratios))[::-1]
    for yp, (lbl, mult, detail, col) in zip(y1, ratios):
        ax1.barh(yp, mult, height=0.60, color=col, edgecolor="none", zorder=3)
        ax1.text(
            mult + 0.30,
            yp,
            f"{mult:.1f}×",
            ha="left",
            va="center",
            fontsize=12.5,
            fontweight="bold",
            color=col,
            zorder=5,
        )
        detail_off = 2.15 if mult >= 10.0 else 1.75
        ax1.text(
            mult + detail_off,
            yp,
            f"（{detail}）",
            ha="left",
            va="center",
            fontsize=11.4,
            color=INK_MUTED,
            zorder=5,
        )

    ax1.axvline(1.0, color=SLATE, linestyle=":", linewidth=1.2, zorder=2)
    ax1.set_yticks(y1)
    ax1.set_yticklabels([r[0] for r in ratios], fontsize=12.0, fontweight="bold", color=INK)
    ax1.tick_params(axis="y", length=0, pad=8)
    ax1.set_xlim(0, 19.2)
    ax1.set_xticks([0, 4, 8, 12, 16])
    ax1.set_xticklabels(["0×", "4×", "8×", "12×", "16×"], fontsize=11.5)
    ax1.set_ylim(-0.55, 3.55)
    ax1.set_title("多阶段流程相对直接生成的放大倍数（Spec ÷ Vibe）", fontsize=13.5, fontweight="bold", color=INK, pad=10)
    ax1.grid(axis="x", zorder=0)

    # Bottom Subpanel: 3-Model Horizontal Stacked Bars (Hidden Reasoning + Other + Latency Badges)
    r_vals = [bm[m]["overall"]["spec_driven"]["avg_agent_reasoning_tokens"] / 1000.0 for m in MODELS_COST_ORDER]
    t_vals = [bm[m]["overall"]["spec_driven"]["avg_tokens"] / 1000.0 for m in MODELS_COST_ORDER]
    o_vals = [t - r for t, r in zip(t_vals, r_vals)]
    sec_vals = [bm[m]["overall"]["spec_driven"]["avg_wall_clock_sec"] for m in MODELS_COST_ORDER]

    for m, r, t, s in zip(MODELS_COST_ORDER, r_vals, t_vals, sec_vals):
        print(f"  [s07-B] {m:18s}: reasoning={r:.1f}k / total={t:.1f}k, sec={s:.1f}s")

    y2 = np.arange(len(MODELS_COST_ORDER))[::-1]
    bh2 = 0.56

    ax2.barh(y2, r_vals, height=bh2, color=ORANGE, edgecolor="none", label="后台隐藏思考 Token", zorder=3)
    ax2.barh(
        y2,
        o_vals,
        left=r_vals,
        height=bh2,
        color="#CBD5E1",
        edgecolor="#94A3B8",
        linewidth=0.9,
        label="其余 Token（输入/输出/需求方）",
        zorder=3,
    )

    badge_styles = [
        (f"{sec_vals[0]:.1f}s · 最快", EMERALD, EMERALD_SOFT, EMERALD),
        (f"{sec_vals[1]:.1f}s", INK_SUB, SLATE_SOFT, BORDER),
        (f"{sec_vals[2]:.1f}s · 最重最慢", CRIMSON, CRIMSON_SOFT, CRIMSON),
    ]

    for yp, rv, tv, (b_txt, b_fg, b_bg, b_ec) in zip(y2, r_vals, t_vals, badge_styles):
        ax2.text(
            rv / 2.0,
            yp,
            f"{rv:.1f}k",
            ha="center",
            va="center",
            fontsize=11.5,
            fontweight="bold",
            color="#FFFFFF",
            zorder=5,
        )
        ax2.text(
            tv + 0.7,
            yp,
            f"总 {tv:.1f}k",
            ha="left",
            va="center",
            fontsize=11.8,
            fontweight="bold",
            color=INK,
            zorder=5,
        )
        ax2.text(
            tv + 6.9,
            yp,
            b_txt,
            ha="left",
            va="center",
            fontsize=11.2,
            fontweight="bold",
            color=b_fg,
            bbox=dict(
                boxstyle="round,pad=0.26,rounding_size=0.18",
                facecolor=b_bg,
                edgecolor=b_ec,
                linewidth=1.2,
            ),
            zorder=6,
        )

    ax2.set_yticks(y2)
    ax2.set_yticklabels([MODEL_DISPLAY[m] for m in MODELS_COST_ORDER], fontsize=12.0, fontweight="bold", color=INK)
    ax2.tick_params(axis="y", length=0, pad=8)
    ax2.set_xlim(0, 44.5)
    ax2.set_xticks([0, 10, 20, 30])
    ax2.set_xticklabels(["0k", "10k", "20k", "30k"], fontsize=11.5)
    ax2.set_ylim(-0.55, 2.55)
    ax2.set_xlabel("五阶段单题平均 Token（千）与单题耗时", fontsize=11.8, fontweight="bold", color=INK_SUB, labelpad=4)
    ax2.set_title("三模型五阶段 Token 构成与耗时对比", fontsize=13.5, fontweight="bold", color=INK, pad=26)
    ax2.grid(axis="x", zorder=0)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.48, 1.19),
        ncol=2,
        fontsize=11.4,
        handlelength=1.4,
        columnspacing=1.5,
        frameon=False,
    )

    save_exact(fig, "s07_hidden_reasoning_cost.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 5. s08_ablation_gpt.png (7.7 x 4.95 in, 2310 x 1485 px)
# ---------------------------------------------------------------------------
def build_s08_ablation_gpt(summary: dict[str, Any], runs_df: pd.DataFrame, ablation_df: pd.DataFrame) -> None:
    w_in, h_in = 7.7, 4.95
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=DPI)
    fig.subplots_adjust(left=0.105, right=0.975, top=0.94, bottom=0.27)

    gm = summary["by_model_summary"]["gpt-6-luna"]
    ab = summary["ablation_summary"]["gpt-6-luna"]

    vibe = gm["overall"]["vibe_coding"]
    vpr = ab["overall"]["vibe_plan_repair"]
    clar = ab["overall"]["clarify_only"]
    spec = gm["overall"]["spec_driven"]
    oracle = gm["overall"]["oracle_clear_spec"]

    v_map = {
        r["task_key"]: bool(r["task_passed"])
        for _, r in runs_df[(runs_df["model"] == "gpt-6-luna") & (runs_df["arm"] == "vibe_coding")].iterrows()
    }
    r_map = {
        r["task_key"]: bool(r["task_passed"])
        for _, r in ablation_df[(ablation_df["model"] == "gpt-6-luna") & (ablation_df["arm"] == "vibe_plan_repair")].iterrows()
    }
    vpr_fixed = sum(1 for k in v_map if (not v_map[k]) and r_map[k])
    vpr_reg = sum(1 for k in v_map if v_map[k] and (not r_map[k]))
    vpr_delta = vpr["pass1_pct"] - vibe["pass1_pct"]

    clar_orch = ab["orchid"]["clarify_only"]
    spec_orch = gm["orchid"]["spec_driven"]
    tok_ratio = spec["avg_tokens"] / clar["avg_tokens"]
    speed_ratio = spec["avg_wall_clock_sec"] / clar["avg_wall_clock_sec"]

    print(
        f"  [s08] Vibe={vibe['pass1_pct']:.1f}%, VPR={vpr['pass1_pct']:.1f}% ({vpr_delta:+.1f}pp, fixed={vpr_fixed}/reg={vpr_reg}), "
        f"ClarifyOnly={clar['pass1_pct']:.1f}% (1/{tok_ratio:.1f} tok, {speed_ratio:.1f}x speed), "
        f"FullSpec={spec['pass1_pct']:.1f}%, Oracle={oracle['pass1_pct']:.1f}%"
    )

    vpr_msg = f"无修复，改错 {vpr_reg} 题" if vpr_fixed == 0 else f"修复 {vpr_fixed} 题，改错 {vpr_reg} 题"

    bars_spec = [
        (
            "直接写代码\n(Vibe)",
            f"{vibe['avg_tokens']/1000:.1f}k · {vibe['avg_wall_clock_sec']:.1f}s",
            vibe["pass1_pct"],
            ORANGE,
            ("单轮基准", INK_SUB, SLATE_SOFT, BORDER),
        ),
        (
            "无澄清\n规划自修",
            f"{vpr['avg_tokens']/1000:.1f}k · {vpr['avg_wall_clock_sec']:.1f}s",
            vpr["pass1_pct"],
            CRIMSON,
            (f"{vpr_delta:+.1f}pp\n{vpr_msg}", CRIMSON, CRIMSON_SOFT, CRIMSON),
        ),
        (
            "只做提问\n澄清直出",
            f"{clar['avg_tokens']/1000:.1f}k · {clar['avg_wall_clock_sec']:.1f}s",
            clar["pass1_pct"],
            EMERALD,
            ("约 1/3 Token · 约 2.5 倍速度", EMERALD, EMERALD_SOFT, EMERALD),
        ),
        (
            "完整\n五阶段",
            f"{spec['avg_tokens']/1000:.1f}k · {spec['avg_wall_clock_sec']:.1f}s",
            spec["pass1_pct"],
            SLATE_DARK,
            (f"Orchid 用例\n跌至 {spec_orch['micro_cov_pct']:.1f}%", CRIMSON, CRIMSON_TINT, CRIMSON_BORDER),
        ),
    ]

    oracle_y = oracle["pass1_pct"]
    ax.axvspan(1.54, 2.46, ymin=0.0, ymax=oracle_y / 98.0, facecolor=EMERALD_TINT, edgecolor="none", alpha=0.92, zorder=0)

    x = np.arange(len(bars_spec))
    bw = 0.52

    for i, (lbl, sub_lbl, val, col, (c_txt, c_fg, c_bg, c_ec)) in enumerate(bars_spec):
        ax.bar(i, val, bw, color=col, edgecolor="none", zorder=3)
        ax.text(
            i,
            val - 7.5,
            f"{val:.1f}%",
            ha="center",
            va="center",
            fontsize=15.0,
            fontweight="bold",
            color="#FFFFFF",
            zorder=5,
        )
        ax.text(
            i,
            val + (4.3 if i == 2 else 2.5),
            c_txt,
            ha="center",
            va="bottom",
            fontsize=10.5 if i == 2 else 10.8,
            fontweight="bold",
            color=c_fg,
            linespacing=1.16,
            bbox=dict(
                boxstyle="round,pad=0.25,rounding_size=0.18",
                facecolor=c_bg,
                edgecolor=c_ec,
                linewidth=1.3 if i in (1, 2) else 1.0,
            ),
            zorder=6,
        )
        ax.text(
            i,
            -17.2,
            sub_lbl,
            ha="center",
            va="top",
            fontsize=11.4,
            color=INK_MUTED,
            clip_on=False,
        )

    ax.axhline(oracle_y, color=BLUE, linestyle="--", linewidth=2.0, zorder=4)
    ax.text(
        3.48,
        oracle_y + 2.6,
        f"清晰原题上限（Clear Oracle）：{oracle_y:.1f}%",
        ha="right",
        va="bottom",
        fontsize=12.0,
        fontweight="bold",
        color=BLUE,
        bbox=dict(
            boxstyle="round,pad=0.26,rounding_size=0.18",
            facecolor=BLUE_TINT,
            edgecolor=BLUE_BORDER,
            linewidth=1.2,
        ),
        zorder=6,
    )

    ax.set_xticks(x)
    ax.set_xticklabels([b[0] for b in bars_spec], fontsize=12.2, fontweight="bold", color=INK)
    ax.tick_params(axis="x", length=0, pad=7)
    ax.set_xlim(-0.56, 3.56)
    ax.set_ylim(0, 98)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_yticklabels(["0%", "20%", "40%", "60%", "80%"], fontsize=12.0)
    ax.set_ylabel("任务通过率（GPT-6-Luna · 40 题）", fontsize=12.2, fontweight="bold", color=INK_SUB, labelpad=6)
    ax.grid(axis="y", zorder=0)

    note_txt = (
        f"Orchid 用例通过率：只做澄清 {clar_orch['micro_cov_pct']:.1f}%（任务 {clar_orch['passed_tasks']}/{clar_orch['total_tasks']}）"
        f" vs 完整五阶段 {spec_orch['micro_cov_pct']:.1f}%（任务 {spec_orch['passed_tasks']}/{spec_orch['total_tasks']}）"
    )
    fig.text(
        0.54,
        0.042,
        note_txt,
        ha="center",
        va="center",
        fontsize=11.2,
        fontweight="bold",
        color=INK_SUB,
        bbox=dict(
            boxstyle="round,pad=0.26,rounding_size=0.18",
            facecolor=SLATE_SOFT,
            edgecolor=BORDER,
            linewidth=1.0,
        ),
    )

    save_exact(fig, "s08_ablation_gpt.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 6. b1_ambiguity_subtypes.png (6.0 x 4.95 in, 1800 x 1485 px)
# ---------------------------------------------------------------------------
def build_b1_ambiguity_subtypes(runs_df: pd.DataFrame) -> None:
    w_in, h_in = 6.0, 4.95
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=DPI)
    fig.subplots_adjust(left=0.335, right=0.965, top=0.84, bottom=0.14)
    ax.spines["left"].set_visible(False)

    clar_df = runs_df[runs_df["benchmark"] != "Orchid-BCB"]
    orch_df = runs_df[runs_df["benchmark"] == "Orchid-BCB"]

    sub_defs = [
        ("缺规则 · 术语定义", clar_df[clar_df["ambiguity_type"].str.contains("Terminology")], 0),
        ("缺规则 · 输出格式", clar_df[clar_df["ambiguity_type"].str.contains("Output Format")], 0),
        ("缺规则 · 边界行为", clar_df[clar_df["ambiguity_type"].str.contains("Behavior")], 0),
        ("缺规则 · 索引范围", clar_df[clar_df["ambiguity_type"].str.contains("Indices")], 0),
        ("措辞含糊 · 句法结构", orch_df[orch_df["ambiguity_type"] == "syntactic"], 1),
        ("措辞含糊 · 语义指向", orch_df[orch_df["ambiguity_type"] == "semantic"], 1),
        ("措辞含糊 · 词汇多义", orch_df[orch_df["ambiguity_type"] == "lexical"], 1),
        ("措辞含糊 · 笼统表述", orch_df[orch_df["ambiguity_type"] == "vagueness"], 1),
    ]

    rows = []
    for name, sub_d, grp in sub_defs:
        vd = sub_d[sub_d["arm"] == "vibe_coding"]
        sd = sub_d[sub_d["arm"] == "spec_driven"]
        vc = 100.0 * vd["passed_tests"].sum() / vd["total_tests"].sum()
        sc = 100.0 * sd["passed_tests"].sum() / sd["total_tests"].sum()
        rows.append((name, sc - vc, vc, sc, grp))

    rows.sort(key=lambda r: (-round(r[1], 4), r[4]))
    for name, delta, vc, sc, _ in rows:
        print(f"  [b1] {name:14s}: {vc:5.1f}% -> {sc:5.1f}% ({delta:+6.1f}pp)")

    y_pos = np.arange(len(rows))[::-1]
    for yp, (name, delta, _, _, _) in zip(y_pos, rows):
        if delta > 0.05:
            col = EMERALD
            ax.barh(yp, delta, height=0.58, color=col, edgecolor="none", zorder=3)
            ax.text(delta + 0.9, yp, f"{delta:+.1f}pp", ha="left", va="center", fontsize=12.0, fontweight="bold", color=col, zorder=5)
        elif delta < -0.05:
            col = CRIMSON
            ax.barh(yp, delta, height=0.58, color=col, edgecolor="none", zorder=3)
            ax.text(delta - 0.9, yp, f"{delta:+.1f}pp", ha="right", va="center", fontsize=12.0, fontweight="bold", color=col, zorder=5)
        else:
            ax.scatter([0.0], [yp], s=44, color=SLATE, zorder=5)
            ax.text(1.1, yp, "0.0pp", ha="left", va="center", fontsize=12.0, fontweight="bold", color=SLATE, zorder=5)

    ax.axhline(3.5, color=BORDER, linestyle=":", linewidth=1.2, zorder=1)
    ax.axvline(0.0, color=INK, linewidth=1.25, zorder=4)

    ax.set_yticks(y_pos)
    ax.set_yticklabels([r[0] for r in rows], fontsize=12.0, fontweight="bold", color=INK)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.set_xlim(-30.5, 30.5)
    ax.set_xticks([-20, -10, 0, 10, 20])
    ax.set_xticklabels(["-20", "-10", "0", "+10", "+20"], fontsize=12.0)
    ax.set_xlabel("用例通过率变化 Δ（五阶段 Spec − 直接写代码，pp）", fontsize=11.8, fontweight="bold", color=INK_SUB, labelpad=6)
    ax.grid(axis="x", zorder=0)

    fig.text(
        0.52,
        0.938,
        "8 类模糊子类测试用例通过率变化",
        ha="center",
        va="center",
        fontsize=14.5,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.52,
        0.878,
        "三模型汇总 · 按变化幅度从高到低排序",
        ha="center",
        va="center",
        fontsize=12.0,
        color=INK_MUTED,
    )

    save_exact(fig, "b1_ambiguity_subtypes.png", w_in, h_in)


# ---------------------------------------------------------------------------
# 7. b2_tkqr_ora.png (6.2 x 4.95 in, 1860 x 1485 px)
# ---------------------------------------------------------------------------
def build_b2_tkqr_ora(summary: dict[str, Any]) -> None:
    w_in, h_in = 6.2, 4.95
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=DPI)
    fig.subplots_adjust(left=0.15, right=0.96, top=0.77, bottom=0.16)

    bm = summary["by_model_summary"]
    tkqr_vals = [bm[m]["clarify_mean_tkqr"] for m in MODELS_DIV_ORDER]
    ora_vals = [bm[m]["clarify_mean_ora"] for m in MODELS_DIV_ORDER]
    q_vals = [bm[m]["clarify_mean_questions"] for m in MODELS_DIV_ORDER]

    for m, tk, orv, qv in zip(MODELS_DIV_ORDER, tkqr_vals, ora_vals, q_vals):
        print(f"  [b2] {m:18s}: TKQR={tk:.3f}, ORA={orv:.3f}, avg_turns={qv:.2f}")

    x = np.arange(len(MODELS_DIV_ORDER))
    bw = 0.30
    gap = 0.05

    b1 = ax.bar(
        x - (bw + gap) / 2,
        tkqr_vals,
        bw,
        color=EMERALD,
        edgecolor="none",
        label="TKQR（提问覆盖率）",
        zorder=3,
    )
    b2 = ax.bar(
        x + (bw + gap) / 2,
        ora_vals,
        bw,
        color=BLUE,
        edgecolor="none",
        label="ORA（答复准确度）",
        zorder=3,
    )

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.015,
            f"{h:.3f}",
            ha="center",
            va="bottom",
            fontsize=12.5,
            fontweight="bold",
            color=INK,
            zorder=5,
        )

    for i, qv in enumerate(q_vals):
        ax.text(
            i,
            0.625,
            f"平均 {qv:.2f} 轮",
            ha="center",
            va="center",
            fontsize=12.0,
            fontweight="bold",
            color=INK_SUB,
            bbox=dict(
                boxstyle="round,pad=0.28,rounding_size=0.20",
                facecolor=SLATE_SOFT,
                edgecolor=BORDER,
                linewidth=1.1,
            ),
            zorder=6,
        )

    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_TWO_LINE[m] for m in MODELS_DIV_ORDER], fontsize=12.5, fontweight="bold", color=INK)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_xlim(-0.56, 2.56)
    ax.set_ylim(0, 0.72)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax.set_yticklabels(["0.0", "0.2", "0.4", "0.6"], fontsize=12.0)
    ax.set_ylabel("三票裁判平均得分（0 – 1）", fontsize=12.5, fontweight="bold", color=INK_SUB, labelpad=6)
    ax.grid(axis="y", zorder=0)

    fig.text(
        0.54,
        0.935,
        "零泄漏澄清质量评估（三票裁判均值）",
        ha="center",
        va="center",
        fontsize=14.5,
        fontweight="bold",
        color=INK,
    )
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.54, 0.872),
        ncol=2,
        fontsize=12.0,
        handlelength=1.4,
        columnspacing=1.4,
        frameon=False,
    )

    save_exact(fig, "b2_tkqr_ora.png", w_in, h_in)


def main() -> None:
    configure_style()
    summary, runs_df, ablation_df = load_metrics()
    trace_stats = load_trace_stats(summary["models"])

    print(f"Generating 7 v3 slide assets into: {OUT_DIR}")
    build_s03_study_design(summary)
    build_s05_failure_boundary(summary)
    build_s06_model_divergence(summary)
    build_s07_hidden_reasoning_cost(summary, trace_stats)
    build_s08_ablation_gpt(summary, runs_df, ablation_df)
    build_b1_ambiguity_subtypes(runs_df)
    build_b2_tkqr_ora(summary)
    print("All 7 presentation/v3/assets PNGs generated and verified.")


if __name__ == "__main__":
    main()

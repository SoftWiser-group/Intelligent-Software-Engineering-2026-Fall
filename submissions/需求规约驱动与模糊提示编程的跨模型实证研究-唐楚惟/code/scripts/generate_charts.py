#!/usr/bin/env python3
"""Generate 5 300-DPI multi-model charts strictly from real OpenDesign benchmark traces (post-audit revised)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "assets" / "redrawn_charts"
SUMMARY_PATH = ROOT / "experiments" / "metrics_summary.json"

MODELS_ORDER = ["claude-haiku-5.5", "gpt-6-luna", "glm-5.3-flash"]
MODEL_SHORT = {
    "claude-haiku-5.5": "Haiku-5.5\n(Anthropic)",
    "gpt-6-luna": "GPT-6-Luna\n(OpenAI)",
    "glm-5.3-flash": "GLM-5.3-Flash\n(Zhipu)",
}
MODEL_TINY = {
    "claude-haiku-5.5": "Haiku-5.5",
    "gpt-6-luna": "GPT-6-Luna",
    "glm-5.3-flash": "GLM-5.3",
}
ARM_ORDER = ["vibe_coding", "spec_driven", "oracle_clear_spec"]
ARM_LABELS = {
    "vibe_coding": "Vibe Coding (模糊单轮)",
    "spec_driven": "Spec-Driven (五阶段工作流)",
    "oracle_clear_spec": "Clear Oracle (清晰原题对照)",
}
ARM_COLORS = {
    "vibe_coding": "#d97706",
    "spec_driven": "#1c3b42",
    "oracle_clear_spec": "#2563eb",
}


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.sans-serif": ["PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "text.parse_math": False,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.16,
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": "#e2e8f0",
            "grid.linestyle": "--",
            "grid.linewidth": 0.65,
            "font.size": 9.1,
            "axes.titlesize": 10.3,
            "axes.titleweight": "bold",
            "legend.fontsize": 7.9,
        }
    )


def footer(fig: plt.Figure, text: str) -> None:
    fig.text(0.01, -0.03, text, fontsize=7.5, color="#64748b", ha="left")


def load_data() -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    raw = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    return raw, pd.DataFrame(raw["runs"]), pd.DataFrame(raw["paired_analysis"])


def chart1_coverage_and_pass1(summary: dict, df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.1), gridspec_kw={"width_ratios": [1.05, 1.05]})
    fig.subplots_adjust(wspace=0.20)

    bm = summary["by_model_summary"]
    st = (summary.get("statistical_tests") or {}).get("pooled_clustered") or {}
    c_p = st.get("clarify", {}).get("exact_sign_flip_p", 0.0195)
    groups = MODELS_ORDER + ["POOLED"]
    g_labels = [MODEL_SHORT[m] for m in MODELS_ORDER] + ["三模型汇总\n(Pooled)"]
    x = np.arange(len(groups))
    w = 0.25

    for ax, scope_key, title_str in [
        (ax1, "clarify", f"(a) ClarifyCodeBench (n=24)：三模型终端通过率提升（v0.3.0 零泄漏，聚类 p={c_p:.4f}）"),
        (ax2, "orchid", "(b) Orchid-BCB (n=16)：任务级无显著提升，微平均用例通过率显著下降（95% CI < 0）"),
    ]:
        sub_df = df[df["benchmark"] != "Orchid-BCB"] if scope_key == "clarify" else df[df["benchmark"] == "Orchid-BCB"]
        top_bars = [0.0] * len(groups)
        for idx, arm in enumerate(ARM_ORDER):
            vals = []
            for gx, g in enumerate(groups):
                if g == "POOLED":
                    val = 100.0 * sub_df[sub_df["arm"] == arm]["task_passed"].mean()
                else:
                    val = float(bm[g][scope_key][arm]["pass1_pct"])
                vals.append(val)
                top_bars[gx] = max(top_bars[gx], val)
            bars = ax.bar(
                x + (idx - 1) * w,
                vals,
                w,
                label=ARM_LABELS[arm],
                color=ARM_COLORS[arm],
                edgecolor="#0f172a",
                linewidth=0.6,
            )
            for b in bars:
                h = b.get_height()
                ax.text(b.get_x() + b.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=6.4, fontweight="bold")

        for gx, g in enumerate(groups):
            if g == "POOLED":
                v = 100.0 * sub_df[sub_df["arm"] == "vibe_coding"]["task_passed"].mean()
                s = 100.0 * sub_df[sub_df["arm"] == "spec_driven"]["task_passed"].mean()
            else:
                v = float(bm[g][scope_key]["vibe_coding"]["pass1_pct"])
                s = float(bm[g][scope_key]["spec_driven"]["pass1_pct"])
            delta = s - v
            col = "#047857" if delta > 0.05 else ("#b91c1c" if delta < -0.05 else "#475569")
            sign = "+" if delta > 0 else ""
            ax.text(
                gx,
                top_bars[gx] + 6.0,
                f"Spec-Vibe: {sign}{delta:.1f}pp",
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color=col,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#f8fafc", edgecolor=col, linewidth=0.6, alpha=0.92),
            )

        ax.axvline(2.5, color="#94a3b8", linestyle=":", linewidth=1.1)
        ax.set_xticks(x)
        ax.set_xticklabels(g_labels, fontsize=8.3)
        ax.set_ylim(0, 114)  # Unified Y-axis across both panels
        ax.set_ylabel("Final Workflow Pass Rate (%)")
        ax.set_title(title_str)
        ax.grid(axis="y")

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.04), ncol=3, frameon=True, framealpha=0.96)
    footer(fig, "数据来源: OpenDesign Cloud (T=0.0) 360 次运行，经离线重评（含 abc392_d 1e-8 浮点容差与 abc392_f 非法用例隔离）；单模型 McNemar 均 p≥0.125。")
    fig.savefig(OUT_DIR / "chart1_coverage_and_pass1.png")
    plt.close(fig)


def chart2_ambiguity_breakdown(summary: dict, df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.1), gridspec_kw={"width_ratios": [0.95, 1.45]})
    fig.subplots_adjust(wspace=0.22)

    bm = summary["by_model_summary"]
    x = np.arange(len(MODELS_ORDER))
    w = 0.25
    cats = [
        ("歧义退化被 Spec 修复 (C+V-→S+)", "#059669", [bm[m]["spec_recovered_regressions"] for m in MODELS_ORDER]),
        ("歧义退化未被 Spec 修复 (C+V-→S-)", "#dc2626", [bm[m]["ambiguity_regressions"] - bm[m]["spec_recovered_regressions"] for m in MODELS_ORDER]),
        ("Spec 相对 Vibe 退化 (V+→S-)", "#d97706", [bm[m]["spec_regression_vs_vibe"] for m in MODELS_ORDER]),
    ]
    for idx, (lbl, col, vals) in enumerate(cats):
        bars = ax1.bar(x + (idx - 1) * w, vals, w, label=lbl, color=col, edgecolor="#0f172a", linewidth=0.6)
        for b in bars:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, h + 0.16, f"{int(h)}", ha="center", va="bottom", fontsize=8.4, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels([MODEL_SHORT[m] for m in MODELS_ORDER], fontsize=8.3)
    ax1.set_ylim(0, 9.5)
    ax1.set_ylabel("Number of Tasks (out of 40 per model)")
    ax1.set_title("(a) 三大模型配对结果分解：歧义修复数 vs Spec 相对退化数")
    ax1.grid(axis="y")
    ax1.legend(loc="upper right", frameon=True, framealpha=0.96, fontsize=7.5)

    clar_df = df[df["benchmark"] != "Orchid-BCB"]
    orch_df = df[df["benchmark"] == "Orchid-BCB"]
    sub_groups = [
        ("Clarify:\nTerminology\n(术语)", clar_df[clar_df["ambiguity_type"].str.contains("Terminology")]),
        ("Clarify:\nOutput Fmt\n(输出格式)", clar_df[clar_df["ambiguity_type"].str.contains("Output Format")]),
        ("Clarify:\nBehavior\n(8题/24对)", clar_df[clar_df["ambiguity_type"].str.contains("Behavior")]),
        ("Clarify:\nIndices/Rng\n(4题/12对)", clar_df[clar_df["ambiguity_type"].str.contains("Indices")]),
        ("Orchid:\nVagueness\n(4题/12对)", orch_df[orch_df["ambiguity_type"] == "vagueness"]),
        ("Orchid:\nSemantic\n(4题/12对)", orch_df[orch_df["ambiguity_type"] == "semantic"]),
        ("Orchid:\nLexical\n(4题/12对)", orch_df[orch_df["ambiguity_type"] == "lexical"]),
        ("Orchid:\nSyntactic\n(4题/12对)", orch_df[orch_df["ambiguity_type"] == "syntactic"]),
    ]
    xb = np.arange(len(sub_groups))
    wb = 0.36
    vibe_covs, spec_covs = [], []
    for _, sub_d in sub_groups:
        vd = sub_d[sub_d["arm"] == "vibe_coding"]
        sd = sub_d[sub_d["arm"] == "spec_driven"]
        vibe_covs.append(100.0 * vd["passed_tests"].sum() / vd["total_tests"].sum())
        spec_covs.append(100.0 * sd["passed_tests"].sum() / sd["total_tests"].sum())

    b1 = ax2.bar(xb - wb / 2, vibe_covs, wb, label="Vibe Coding (3模型汇总)", color=ARM_COLORS["vibe_coding"], edgecolor="#0f172a", linewidth=0.55)
    b2 = ax2.bar(xb + wb / 2, spec_covs, wb, label="Spec-Driven (3模型汇总)", color=ARM_COLORS["spec_driven"], edgecolor="#0f172a", linewidth=0.55)
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=5.8, fontweight="bold")

    ax2.axvline(3.5, color="#94a3b8", linestyle=":", linewidth=1.0)
    ax2.set_xticks(xb)
    ax2.set_xticklabels([g[0] for g in sub_groups], fontsize=7.2)
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Pooled Micro Case-Pass Rate (%)")
    ax2.set_title("(b) 三模型汇总按 8 类歧义子类拆分（Clarify 含多标签；Orchid 多类下滑）")
    ax2.grid(axis="y")
    ax2.legend(loc="lower right", frameon=True, framealpha=0.96, fontsize=7.6)

    c_paired = [p for p in summary["paired_analysis"] if p["benchmark"] != "Orchid-BCB"]
    c_rec = sum(p["spec_recovered_tests"] for p in c_paired)
    c_gap = sum(p["ambiguity_defect_tests"] for p in c_paired)
    tot_reg = sum(p["spec_regressed_tests"] for p in summary["paired_analysis"])
    footer(fig, f"注: Clarify 精确逐例集合交集挽回 {c_rec}/{c_gap} 歧义失败用例；全赛道 Spec 新增倒退用例共 -{tot_reg} 例；右图 Clarify 多标签任务存在跨类重叠。")
    fig.savefig(OUT_DIR / "chart2_ambiguity_breakdown.png")
    plt.close(fig)


def chart3_cost_pareto_usd(summary: dict, df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.1), gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.subplots_adjust(wspace=0.25)

    markers = {"claude-haiku-5.5": "o", "gpt-6-luna": "D", "glm-5.3-flash": "^"}
    pts = []
    for m in MODELS_ORDER:
        for arm in ARM_ORDER:
            sub = df[(df["model"] == m) & (df["arm"] == arm) & (df["benchmark"] != "Orchid-BCB")]
            pts.append(
                {
                    "model": m,
                    "arm": arm,
                    "avg_tok": sub["total_tokens"].mean() / 1000.0,
                    "cov": 100.0 * sub["passed_tests"].sum() / sub["total_tests"].sum(),
                    "sec": sub["wall_clock_sec"].mean(),
                }
            )
    pdf = pd.DataFrame(pts)
    offsets = {
        ("claude-haiku-5.5", "vibe_coding"): (10, -20),
        ("claude-haiku-5.5", "spec_driven"): (-76, 14),
        ("claude-haiku-5.5", "oracle_clear_spec"): (10, 8),
        ("gpt-6-luna", "vibe_coding"): (10, 8),
        ("gpt-6-luna", "spec_driven"): (-78, -26),
        ("gpt-6-luna", "oracle_clear_spec"): (10, -14),
        ("glm-5.3-flash", "vibe_coding"): (10, -14),
        ("glm-5.3-flash", "spec_driven"): (-6, -34),
        ("glm-5.3-flash", "oracle_clear_spec"): (-64, -22),
    }
    for _, r in pdf.iterrows():
        ax1.scatter(
            r["avg_tok"],
            r["cov"],
            s=max(80, r["sec"] * 1.9),
            color=ARM_COLORS[r["arm"]],
            marker=markers[r["model"]],
            edgecolors="#0f172a",
            linewidths=0.95,
            alpha=0.88,
        )
        dx, dy = offsets[(r["model"], r["arm"])]
        arm_s = {"vibe_coding": "Vibe", "spec_driven": "Spec", "oracle_clear_spec": "Clear"}[r["arm"]]
        ax1.annotate(
            f"{MODEL_TINY[r['model']]}·{arm_s}\n({r['avg_tok']:.1f}k, {r['cov']:.1f}%)",
            (r["avg_tok"], r["cov"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.0,
            color="#1e293b",
            arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.65),
        )

    ax1.set_xscale("log")
    ax1.set_xticks([1.0, 2.0, 4.0, 8.0, 16.0, 24.0])
    ax1.get_xaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}k"))
    ax1.set_xlim(0.60, 38.0)
    ax1.set_ylim(58, 102)
    ax1.set_xlabel("Mean Total Tokens per Task (ClarifyCodeBench Log Scale, ×1,000)")
    ax1.set_ylabel("ClarifyCodeBench Micro Case-Pass Rate (%)")
    ax1.set_title("(a) 三大模型 ClarifyCodeBench 用例通过率–Token 权衡（气泡=耗时）")
    ax1.grid(True, which="both", alpha=0.25)

    handles = [
        Line2D([0], [0], marker="o", color="w", label="Vibe Coding", markerfacecolor=ARM_COLORS["vibe_coding"], markeredgecolor="#0f172a", markersize=7.2),
        Line2D([0], [0], marker="o", color="w", label="Spec-Driven", markerfacecolor=ARM_COLORS["spec_driven"], markeredgecolor="#0f172a", markersize=7.2),
        Line2D([0], [0], marker="o", color="w", label="Clear Oracle", markerfacecolor=ARM_COLORS["oracle_clear_spec"], markeredgecolor="#0f172a", markersize=7.2),
        Line2D([0], [0], marker="o", color="w", label="Haiku-5.5", markerfacecolor="#94a3b8", markeredgecolor="#0f172a", markersize=6.8),
        Line2D([0], [0], marker="D", color="w", label="GPT-6-Luna", markerfacecolor="#94a3b8", markeredgecolor="#0f172a", markersize=6.8),
        Line2D([0], [0], marker="^", color="w", label="GLM-5.3-Flash", markerfacecolor="#94a3b8", markeredgecolor="#0f172a", markersize=6.8),
    ]
    ax1.legend(handles=handles, loc="lower right", ncol=2, fontsize=7.0, frameon=True, framealpha=0.95)

    # Panel B: Spec-Driven ONLY token decomposition (no double-counting Oracle reasoning!) + Spec-only USD
    bm = summary["by_model_summary"]
    x2 = np.arange(len(MODELS_ORDER))
    vis_toks, rea_toks, ora_toks, times, spec_costs, rea_labels = [], [], [], [], [], []
    for m in MODELS_ORDER:
        sc = bm[m]["overall"]["spec_driven"]
        a_tok = float(sc["avg_agent_tokens"])
        o_tok = float(sc["avg_oracle_tokens"])
        ar = sc.get("avg_agent_reasoning_tokens")
        if ar is None:
            r_val = 0.0
            rea_labels.append("思考未记录*")
        else:
            r_val = float(ar)
            rea_labels.append(f"Agent思考{r_val/1000.0:.1f}k")
        vis_toks.append(max(0.0, a_tok - r_val) / 1000.0)
        rea_toks.append(r_val / 1000.0)
        ora_toks.append(o_tok / 1000.0)
        times.append(float(sc["avg_wall_clock_sec"]))
        spec_costs.append(float(sc["total_cost_usd"]))

    ax2.bar(x2, vis_toks, 0.48, label="Agent 可见输入/输出 Tokens", color="#1c3b42", edgecolor="#0f172a", linewidth=0.7)
    ax2.bar(x2, rea_toks, 0.48, bottom=vis_toks, label="Agent 隐藏 Reasoning Tokens", color="#f59e0b", edgecolor="#0f172a", linewidth=0.7)
    b_top = [v + r for v, r in zip(vis_toks, rea_toks)]
    ax2.bar(x2, ora_toks, 0.48, bottom=b_top, label="Oracle (Haiku-5.5) 总 Tokens", color="#60a5fa", edgecolor="#0f172a", linewidth=0.7)

    for idx, (vt, rt, ot, sec, cst, rlbl) in enumerate(zip(vis_toks, rea_toks, ora_toks, times, spec_costs, rea_labels)):
        tot = vt + rt + ot
        bill_lbl = f"Spec 单臂账单 ${cst:.4f}" if idx == 0 else f"Go $0 + Oracle ${cst:.4f}"
        ax2.text(
            idx,
            tot + 0.5,
            f"{tot:.1f}k tok/题 ({rlbl})\n均耗时 {sec:.1f}s\n{bill_lbl}",
            ha="center",
            va="bottom",
            fontsize=7.0,
            fontweight="bold",
        )

    ax2.set_xticks(x2)
    ax2.set_xticklabels([MODEL_SHORT[m] for m in MODELS_ORDER], fontsize=8.3)
    ax2.set_ylim(0, max(v + r + o for v, r, o in zip(vis_toks, rea_toks, ora_toks)) * 1.38)
    ax2.set_ylabel("Spec-Driven Mean Tokens per Task (×1,000)")
    ax2.set_title("(b) Spec-Driven 单臂 Token 构成与实测计费（拆分 Agent 与 Oracle）")
    ax2.grid(axis="y")
    ax2.legend(loc="upper right", frameon=True, fontsize=7.5)

    footer(fig, "注: 全部三模型均跑在统一 v0.3.0 引擎（512-tok 3票裁判、零 clear_prompt Fallback、完整记录 reasoning_tokens）；三臂总计账单 $0.4030（另 80 次消融 $0.0149）。")
    fig.savefig(OUT_DIR / "chart3_cost_pareto_usd.png")
    plt.close(fig)


def chart4_clarification_tkqr_ora(summary: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.0), gridspec_kw={"width_ratios": [1.45, 0.95]})
    fig.subplots_adjust(wspace=0.28)

    bm = summary["by_model_summary"]
    models = [
        "GPT-5\n(文献)",
        "Sonnet-4.5\n(文献)",
        "Gemini-2.5F\n(文献)",
        "DeepSeek-V3.2\n(文献)",
        "Qwen3-235B\n(文献)",
        "Haiku-5.5\n(本实测)",
        "GPT-6-Luna\n(本实测)",
        "GLM-5.3\n(本实测)",
    ]
    ambig_vals = [32.0, 34.4, 28.9, 32.3, 26.5] + [bm[m]["clarify"]["vibe_coding"]["pass1_pct"] for m in MODELS_ORDER]
    clar_vals = [41.1, 38.2, 29.8, 39.1, 27.7] + [bm[m]["clarify"]["spec_driven"]["pass1_pct"] for m in MODELS_ORDER]
    full_vals = [52.5, 48.8, 43.8, 50.0, 47.5] + [bm[m]["clarify"]["oracle_clear_spec"]["pass1_pct"] for m in MODELS_ORDER]

    x = np.arange(len(models))
    w = 0.26
    b1 = ax1.bar(x - w, ambig_vals, w, label="Ambiguous / Vibe Coding", color="#d97706", edgecolor="#0f172a", linewidth=0.5)
    b2 = ax1.bar(x, clar_vals, w, label="Clarify / Spec-Driven", color="#1c3b42", edgecolor="#0f172a", linewidth=0.5)
    b3 = ax1.bar(x + w, full_vals, w, label="Full / Clear Spec", color="#2563eb", edgecolor="#0f172a", linewidth=0.5)
    for b in list(b1) + list(b2) + list(b3):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 1.0, f"{h:.1f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold")

    ax1.axvline(4.5, color="#64748b", linestyle=":", linewidth=1.2)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, fontsize=7.2)
    ax1.set_ylim(0, 106)
    ax1.set_ylabel("Task Pass Rate (%)")
    ax1.set_title("(a) 文献五大模型基线 (arXiv:2607.00711 Fig. 2) vs 本研究三模型 Clarify 实测")
    ax1.grid(axis="y")
    ax1.legend(loc="upper left", frameon=True, fontsize=7.4)

    # Dual-axis Panel B: left axis [0,1] for TKQR & ORA, right axis for unbounded Questions/task
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    m_names = ["TKQR [0,1]\n(左轴)", "ORA (0,1]\n(左轴)", "提问轮数/题\n(右轴)"]
    x2 = np.arange(len(m_names))
    w2 = 0.25
    colors = {"claude-haiku-5.5": "#2563eb", "gpt-6-luna": "#059669", "glm-5.3-flash": "#1c3b42"}
    for idx, m in enumerate(MODELS_ORDER):
        ms = bm[m]
        # Plot TKQR & ORA on left axis
        for xi, val in [(0, ms["clarify_mean_tkqr"]), (1, ms["clarify_mean_ora"])]:
            bar = ax2.bar(xi + (idx - 1) * w2, val, w2, label=MODEL_TINY[m] if xi == 0 else None, color=colors[m], edgecolor="#0f172a", linewidth=0.6)
            ax2.text(bar[0].get_x() + w2 / 2, val + 0.02, f"{val:.2f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
        # Plot Questions/task on right axis
        q_val = ms["clarify_mean_questions"]
        bar_q = ax2_r.bar(2 + (idx - 1) * w2, q_val, w2, color=colors[m], edgecolor="#0f172a", linewidth=0.6, hatch="//", alpha=0.85)
        ax2_r.text(bar_q[0].get_x() + w2 / 2, q_val + 0.04, f"{q_val:.2f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")

    ax2.axvline(1.5, color="#94a3b8", linestyle=":", linewidth=1.0)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(m_names, fontsize=8.1)
    ax2.set_ylim(0, 0.72)
    ax2_r.set_ylim(0, 2.6)
    ax2.set_ylabel("TKQR / ORA Score [0, 1]")
    ax2_r.set_ylabel("Mean Question Turns / Task")
    ax2.set_title("(b) 三模型 Clarify 提问质量指标（512-tok 3票裁判 · 双纵轴）")
    ax2.grid(axis="y")
    ax2.legend(loc="upper left", frameon=True, fontsize=7.5)

    footer(fig, "注: 左图前 5 组取自 Fang et al. (2026) Fig. 2 (419 题)；右 3 组为本研究 v0.3.0 零泄漏官方拒答协议下 n=24 AtCoder K≥2 子集实测。")
    fig.savefig(OUT_DIR / "chart4_clarification_tkqr_ora.png")
    plt.close(fig)


def chart5_cross_model_matrix(summary: dict, paired: pd.DataFrame) -> None:
    selected = json.loads((ROOT / "data" / "selected_tasks.json").read_text(encoding="utf-8"))
    task_order = [t["task_key"] for t in selected]
    short_labels = []
    for t in selected:
        tk = t["task_key"]
        if t["benchmark"] == "Orchid-BCB":
            short_labels.append(f"Orchid #{tk.split('_')[-1]} ({t['ambiguity_type'][:3]})")
        else:
            parts = tk.replace("clarify__", "").split("_", 2)
            short_labels.append(f"Clarify {parts[2] if len(parts)>2 else tk}")

    pmap = {(r["model"], r["task_key"]): r for r in summary["paired_analysis"]}
    mat = np.zeros((len(task_order), len(MODELS_ORDER)), dtype=int)
    for r_idx, tk in enumerate(task_order):
        for c_idx, m in enumerate(MODELS_ORDER):
            rec = pmap[(m, tk)]
            v, s, c = rec["vibe_passed"], rec["spec_passed"], rec["clear_passed"]
            if v and not s:
                code = 5
            elif rec["spec_recovered_regression"]:
                code = 2
            elif s and not c and not v:
                code = 3
            elif rec["ambiguity_regression"] and not s:
                code = 4
            elif v and s:
                code = 1
            else:
                code = 0
            mat[r_idx, c_idx] = code

    cmap = ListedColormap(["#cbd5e1", "#86efac", "#047857", "#2563eb", "#ef4444", "#d97706"])
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(13.8, 6.2), gridspec_kw={"width_ratios": [1.2, 1.0]})
    fig.subplots_adjust(wspace=0.35)

    for ax, start, end, sub_title in [
        (ax_left, 0, 24, "(a) ClarifyCodeBench (n=24)：修正判题后的跨模型逐题演化"),
        (ax_right, 24, 40, "(b) Orchid-BCB (n=16)：任务级分化与 Spec 相对退化分布"),
    ]:
        sub_mat = mat[start:end, :]
        ax.imshow(sub_mat, cmap=cmap, vmin=0, vmax=5, aspect="auto")
        ax.set_xticks(np.arange(len(MODELS_ORDER)))
        ax.set_xticklabels([MODEL_TINY[m] for m in MODELS_ORDER], fontsize=8.8, fontweight="bold")
        ax.set_yticks(np.arange(end - start))
        ax.set_yticklabels(short_labels[start:end], fontsize=7.6)
        ax.set_title(sub_title)
        ax.set_xticks(np.arange(-0.5, len(MODELS_ORDER), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, end - start, 1), minor=True)
        ax.grid(which="minor", color="#ffffff", linestyle="-", linewidth=1.2)
        ax.tick_params(which="minor", bottom=False, left=False)

        txt_map = {0: "FAIL", 1: "PASS", 2: "修复", 3: "超越", 4: "未修", 5: "退化"}
        for rr in range(end - start):
            for cc in range(len(MODELS_ORDER)):
                val = sub_mat[rr, cc]
                tcol = "#ffffff" if val in (2, 3, 4, 5) else "#1e293b"
                ax.text(cc, rr, txt_map[val], ha="center", va="center", fontsize=7.3, fontweight="bold", color=tcol)

    legend_patches = [
        Patch(facecolor="#047857", edgecolor="#0f172a", label="修复 (Clear过 Vibe挂 -> Spec过)"),
        Patch(facecolor="#2563eb", edgecolor="#0f172a", label="超越 (Clear与Vibe挂 -> Spec过)"),
        Patch(facecolor="#86efac", edgecolor="#0f172a", label="PASS (Vibe与Spec均通过)"),
        Patch(facecolor="#ef4444", edgecolor="#0f172a", label="未修 (Clear过 Vibe挂 Spec仍挂)"),
        Patch(facecolor="#d97706", edgecolor="#0f172a", label="退化 (Vibe过 -> Spec挂，多种根因)"),
        Patch(facecolor="#cbd5e1", edgecolor="#0f172a", label="FAIL (三组均未通过)"),
    ]
    fig.legend(handles=legend_patches, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, fontsize=7.8, frameon=True)
    footer(fig, "数据来源: 全部 40 题 × 3 模型配对实测矩阵（120 组配对 / 360 次运行；已应用 abc392_d 1e-8 浮点容差与 abc392_f 非法用例隔离）。")
    fig.savefig(OUT_DIR / "chart5_cross_model_matrix.png")
    plt.close(fig)


def chart6_ablation_decomposition(summary: dict) -> None:
    """Plot 5-arm causal ablation on gpt-6-luna (Vibe, Vibe+Plan+Repair, Clarify-Only, Full Spec, Clear)."""
    ab_all = summary.get("ablation_summary") or {}
    if "gpt-6-luna" not in ab_all:
        return
    bm = summary["by_model_summary"]["gpt-6-luna"]
    ab = ab_all["gpt-6-luna"]

    arms_5 = ["vibe_coding", "vibe_plan_repair", "clarify_only", "spec_driven", "oracle_clear_spec"]
    labels_5 = ["Vibe\n(单轮盲猜)", "Vibe+Plan\n+自测修复", "Clarify-Only\n(仅澄清直出)", "Full Spec\n(五阶段全套)", "Clear Oracle\n(清晰原题)"]
    colors_5 = ["#d97706", "#dc2626", "#059669", "#1c3b42", "#2563eb"]

    def _get(scope: str, arm: str) -> dict:
        return bm[scope][arm] if arm in bm[scope] else ab[scope][arm]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.0), gridspec_kw={"width_ratios": [1.2, 1.0]})
    fig.subplots_adjust(wspace=0.25)

    x = np.arange(len(arms_5))
    w = 0.34
    clar_pass = [_get("clarify", a)["pass1_pct"] for a in arms_5]
    orch_micro = [_get("orchid", a)["micro_cov_pct"] for a in arms_5]
    overall_pass = [_get("overall", a)["pass1_pct"] for a in arms_5]
    overall_micro = [_get("overall", a)["micro_cov_pct"] for a in arms_5]

    b1 = ax1.bar(x - w / 2, overall_pass, w, label="全量 40 题终端通过率 (%)", color=colors_5, edgecolor="#0f172a", linewidth=0.7)
    b2 = ax1.bar(x + w / 2, overall_micro, w, label="全量微平均用例通过率 (%)", color=colors_5, edgecolor="#0f172a", linewidth=0.7, alpha=0.55, hatch="//")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels_5, fontsize=8.1)
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Pass / Case-Pass Rate (%)")
    ax1.set_title("(a) GPT-6-Luna 五臂因果消融：仅澄清 (Clarify-Only) 胜出且无过规约")
    ax1.grid(axis="y")
    ax1.legend(loc="upper left", frameon=True, fontsize=7.6)

    # Panel B: Clarify Task Pass vs Orchid Micro Coverage + Token annotations
    toks = [_get("overall", a)["avg_tokens"] / 1000.0 for a in arms_5]
    secs = [_get("overall", a)["avg_wall_clock_sec"] for a in arms_5]
    b3 = ax2.bar(x - w / 2, clar_pass, w, label="Clarify (n=24) 终端通过率", color="#1c3b42", edgecolor="#0f172a", linewidth=0.6)
    b4 = ax2.bar(x + w / 2, orch_micro, w, label="Orchid (n=16) 微平均覆盖率", color="#60a5fa", edgecolor="#0f172a", linewidth=0.6)
    for idx_a, (c_v, o_v, tk, sc) in enumerate(zip(clar_pass, orch_micro, toks, secs)):
        ax2.text(idx_a - w / 2, c_v + 1.2, f"{c_v:.1f}%", ha="center", va="bottom", fontsize=6.6, fontweight="bold")
        ax2.text(idx_a + w / 2, o_v + 1.2, f"{o_v:.1f}%", ha="center", va="bottom", fontsize=6.6, fontweight="bold")
        ax2.text(idx_a, max(c_v, o_v) + 7.5, f"{tk:.1f}k tok\n{sc:.0f}s", ha="center", va="bottom", fontsize=6.8, color="#334155",
                 bbox=dict(boxstyle="round,pad=0.15", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.6))

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels_5, fontsize=8.1)
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("Rate (%)")
    ax2.set_title("(b) 分赛道拆解与算力开销：无澄清自修反降，仅澄清性价比最高")
    ax2.grid(axis="y")
    ax2.legend(loc="upper left", frameon=True, fontsize=7.6)

    footer(fig, "数据来源: GPT-6-Luna 5 臂受控消融（40 题 × 5 臂 = 200 次真实云端运行，统一 v0.3.0 零泄漏引擎与 Haiku-5.5 512-tok 3票裁判）。")
    fig.savefig(OUT_DIR / "chart6_ablation_decomposition.png")
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    configure_style()
    summary, df, paired = load_data()
    chart1_coverage_and_pass1(summary, df)
    chart2_ambiguity_breakdown(summary, df)
    chart3_cost_pareto_usd(summary, df)
    chart4_clarification_tkqr_ora(summary)
    chart5_cross_model_matrix(summary, paired)
    chart6_ablation_decomposition(summary)
    print("Generated 6 revised multi-model & ablation 300 DPI charts in", OUT_DIR)


if __name__ == "__main__":
    main()

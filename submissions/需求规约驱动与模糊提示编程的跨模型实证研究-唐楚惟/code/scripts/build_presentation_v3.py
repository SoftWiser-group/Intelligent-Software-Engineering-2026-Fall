#!/usr/bin/env python3
"""Single-Source-of-Truth builder for presentation/v3/ (13 slides: S01–S11 + B1–B2).

Upgraded "汇报型偏向阅读型" (Presentation-Report hybrid) classroom academic deck:
  - Strictly judge-facing copy (zero internal/meta tags, zero reproducibility/CLI clutter on main slides)
  - Real native **bold** rich-text emphasis in BOTH PPTX and HTML/PDF
  - Asymmetric 2-column layout (1:1 300-DPI chart left + cohesive narrative reading column right) on S03, S05–S08
  - NEW Slide 04: full 360-run 3-model × 3-scope quantitative overview table + reading guide
  - NEW Slide 11: strictly judge-facing team division + dignified academic thank-you
  - Full Windows PowerPoint hardening: Microsoft YaHei (a:latin/a:ea/a:cs), 100% CJK kinsoku (eaLnBrk/hangingPunct/zh-CN),
    shadow.inherit=False on all shapes, explicit PP_ALIGN on all paragraphs & table cells.

Generates 4 strictly synchronized deliverables:
  1. presentation/v3/slides.pptx
  2. presentation/v3/slides.html
  3. presentation/v3/slides.pdf
  4. presentation/v3/speech_script.md

Never modifies v1 presentation/, presentation/v2/, docs/, or experiment files.
"""

from __future__ import annotations

import html as html_lib
import json
import re
import shutil
import struct
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Paths & Shared Physical Asset Contract (1:1 @ 300 DPI)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "experiments" / "metrics_summary.json"
TRACES_DIR = ROOT / "experiments" / "traces"
OUT_DIR = ROOT / "presentation" / "v3"
ASSETS_DIR = OUT_DIR / "assets"

SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
SLIDE_W_PX = 1280
SLIDE_H_PX = 720

FONT_MAIN = "Microsoft YaHei"
FONT_CODE = "Consolas"
CSS_FONT_MAIN = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif'
CSS_FONT_CODE = '"Consolas", "SFMono-Regular", Menlo, Monaco, monospace'

REQUIRED_ASSETS: dict[str, tuple[float, float]] = {
    "s03_study_design.png": (7.7, 5.2),
    "s05_failure_boundary.png": (7.7, 4.95),
    "s06_model_divergence.png": (7.7, 4.95),
    "s07_hidden_reasoning_cost.png": (7.7, 4.95),
    "s08_ablation_gpt.png": (7.7, 4.95),
    "b1_ambiguity_subtypes.png": (6.0, 4.95),
    "b2_tkqr_ora.png": (6.2, 4.95),
}

# Restrained Academic Editorial Palette (WCAG AA >= 4.5:1)
PALETTE: dict[str, tuple[int, int, int]] = {
    "ivory": (250, 250, 248),          # #FAFAF8
    "cover": (15, 23, 42),             # #0F172A
    "white": (255, 255, 255),          # #FFFFFF
    "ink": (15, 23, 42),               # #0F172A
    "body": (51, 65, 85),              # #334155
    "slate": (71, 85, 105),            # #475569
    "muted": (100, 116, 139),          # #64748B
    "border": (226, 232, 240),         # #E2E8F0
    "border_strong": (203, 213, 225),  # #CBD5E1
    "pill_bg": (226, 232, 240),        # #E2E8F0
    "pill_text": (51, 65, 85),         # #334155
    "emerald": (4, 120, 87),           # #047857
    "emerald_soft": (236, 253, 245),   # #ECFDF5
    "emerald_badge": (209, 250, 229),  # #D1FAE5
    "emerald_bright": (52, 211, 153),  # #34D399
    "crimson": (185, 28, 28),          # #B91C1C
    "crimson_soft": (254, 242, 242),   # #FEF2F2
    "crimson_badge": (254, 226, 226),  # #FEE2E2
    "orange": (194, 65, 12),           # #C2410C
    "orange_soft": (255, 247, 237),    # #FFF7ED
    "blue": (29, 78, 216),             # #1D4ED8
    "blue_soft": (239, 246, 255),      # #EFF6FF
    "slate_soft": (241, 245, 249),     # #F1F5F9
    "code_bg": (248, 250, 252),        # #F8FAFC
    "table_head": (30, 41, 59),        # #1E293B
    "table_subhead": (51, 65, 85),     # #334155
    "cover_sub": (226, 232, 240),      # #E2E8F0
    "cover_muted": (148, 163, 184),    # #94A3B8
}


def rgb(name: str) -> RGBColor:
    r, g, b = PALETTE[name]
    return RGBColor(r, g, b)


def hex_color(name: str) -> str:
    r, g, b = PALETTE[name]
    return f"#{r:02X}{g:02X}{b:02X}"


# ---------------------------------------------------------------------------
# Rich-Text Markdown Bold Parser (**...**) for BOTH PPTX & HTML
# ---------------------------------------------------------------------------
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


def parse_bold_runs(text: str) -> list[tuple[str, bool]]:
    """Split text containing **bold** markers into (segment, is_bold) tuples."""
    runs: list[tuple[str, bool]] = []
    pos = 0
    for m in _BOLD_RE.finditer(text):
        if m.start() > pos:
            runs.append((text[pos : m.start()], False))
        runs.append((m.group(1), True))
        pos = m.end()
    if pos < len(text):
        runs.append((text[pos:], False))
    return runs or [(text, False)]


def md_to_html(text: str, bold_color: str | None = None) -> str:
    """Convert **bold** markdown text to safe HTML with real <strong> emphasis."""
    parts: list[str] = []
    style_attr = f' style="color:{hex_color(bold_color)}"' if bold_color else ""
    for seg, is_bold in parse_bold_runs(text):
        esc = html_lib.escape(seg)
        if is_bold:
            parts.append(f"<strong{style_attr}>{esc}</strong>")
        else:
            parts.append(esc)
    return "".join(parts)


# ---------------------------------------------------------------------------
# Dynamic Live Metrics Loader (Single Source of Truth — Zero Drift)
# ---------------------------------------------------------------------------
def load_live_stats() -> dict[str, Any]:
    raw = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    bm = raw["by_model_summary"]
    models: list[str] = raw["models"]
    st = raw["statistical_tests"]
    abl = raw["ablation_summary"]["gpt-6-luna"]

    def pool(scope: str, arm: str) -> dict[str, float]:
        tt = sum(bm[m][scope][arm]["total_tasks"] for m in models)
        pt = sum(bm[m][scope][arm]["passed_tasks"] for m in models)
        tc = sum(bm[m][scope][arm]["total_tests"] for m in models)
        pc = sum(bm[m][scope][arm]["passed_tests"] for m in models)
        tok = sum(bm[m][scope][arm]["avg_tokens"] * bm[m][scope][arm]["total_tasks"] for m in models) / tt
        ag_reas = sum(
            bm[m][scope][arm]["avg_agent_reasoning_tokens"] * bm[m][scope][arm]["total_tasks"] for m in models
        ) / tt
        wall = sum(bm[m][scope][arm]["avg_wall_clock_sec"] * bm[m][scope][arm]["total_tasks"] for m in models) / tt
        return {
            "total_tasks": tt,
            "passed_tasks": pt,
            "pass1_pct": 100.0 * pt / tt,
            "total_tests": tc,
            "passed_tests": pc,
            "micro_pct": 100.0 * pc / tc,
            "avg_tokens": tok,
            "avg_agent_reasoning": ag_reas,
            "avg_wall_sec": wall,
        }

    pooled = {
        scope: {arm: pool(scope, arm) for arm in ("vibe_coding", "spec_driven", "oracle_clear_spec")}
        for scope in ("overall", "clarify", "orchid")
    }

    # Exact set-intersection metrics
    defects_total = sum(bm[m]["ambiguity_defect_tests"] for m in models)
    recovered_total = sum(bm[m]["spec_recovered_tests"] for m in models)
    new_pass_total = sum(bm[m]["spec_new_pass_tests"] for m in models)
    regressed_total = sum(bm[m]["spec_regressed_tests"] for m in models)
    net_delta_total = sum(bm[m]["spec_net_test_delta"] for m in models)

    # Trace-level Agent calls & Stage 5 repair triggers
    agent_calls_by_arm: dict[str, list[int]] = {"vibe_coding": [], "spec_driven": []}
    stage5_triggered = 0
    for m in models:
        for arm in ("vibe_coding", "spec_driven"):
            for fp in sorted((TRACES_DIR / m).glob(f"*__{arm}.json")):
                tr = json.loads(fp.read_text(encoding="utf-8"))
                agent_calls_by_arm[arm].append(sum(1 for t in tr.get("turns", []) if t.get("role") == "agent"))
                if arm == "spec_driven" and len(tr.get("acceptance_rounds", [])) > 1:
                    stage5_triggered += 1

    # GPT VPR paired fix / regression check
    gpt_vibe_pass: dict[str, bool] = {}
    gpt_vpr_pass: dict[str, bool] = {}
    for fp in (TRACES_DIR / "gpt-6-luna").glob("*__vibe_coding.json"):
        tr = json.loads(fp.read_text(encoding="utf-8"))
        gpt_vibe_pass[tr["task_key"]] = bool(tr.get("evaluation", {}).get("task_passed", False))
    for fp in (TRACES_DIR / "gpt-6-luna").glob("*__vibe_plan_repair.json"):
        tr = json.loads(fp.read_text(encoding="utf-8"))
        gpt_vpr_pass[tr["task_key"]] = bool(tr.get("evaluation", {}).get("task_passed", False))
    vpr_fixed = sum(1 for k, vp in gpt_vibe_pass.items() if (not vp) and gpt_vpr_pass.get(k, False))
    vpr_regressed = sum(1 for k, vp in gpt_vibe_pass.items() if vp and (not gpt_vpr_pass.get(k, False)))

    # Orchid Syntactic rate check
    syn_v_p = sum(r["passed_tests"] for r in raw["runs"] if r["arm"] == "vibe_coding" and r.get("ambiguity_type") == "syntactic")
    syn_v_t = sum(r["total_tests"] for r in raw["runs"] if r["arm"] == "vibe_coding" and r.get("ambiguity_type") == "syntactic")

    tkqrs = [bm[m]["clarify_mean_tkqr"] for m in models]
    oras = [bm[m]["clarify_mean_ora"] for m in models]

    return {
        "raw": raw,
        "models": models,
        "bm": bm,
        "st": st,
        "abl": abl,
        "pooled": pooled,
        "total_runs_all": int(raw["total_runs_including_ablations"]),
        "total_runs_main": int(raw["total_runs"]),
        "clarify_micro_delta": pooled["clarify"]["spec_driven"]["micro_pct"] - pooled["clarify"]["vibe_coding"]["micro_pct"],
        "orchid_micro_delta": pooled["orchid"]["spec_driven"]["micro_pct"] - pooled["orchid"]["vibe_coding"]["micro_pct"],
        "overall_tok_mult": pooled["overall"]["spec_driven"]["avg_tokens"] / pooled["overall"]["vibe_coding"]["avg_tokens"],
        "overall_reas_mult": pooled["overall"]["spec_driven"]["avg_agent_reasoning"]
        / pooled["overall"]["vibe_coding"]["avg_agent_reasoning"],
        "overall_wall_mult": pooled["overall"]["spec_driven"]["avg_wall_sec"] / pooled["overall"]["vibe_coding"]["avg_wall_sec"],
        "spec_calls_mean": sum(agent_calls_by_arm["spec_driven"]) / len(agent_calls_by_arm["spec_driven"]),
        "stage5_triggered": stage5_triggered,
        "defects_total": defects_total,
        "recovered_total": recovered_total,
        "recovered_pct": 100.0 * recovered_total / defects_total,
        "new_pass_total": new_pass_total,
        "regressed_total": regressed_total,
        "net_delta_total": net_delta_total,
        "vpr_fixed": vpr_fixed,
        "vpr_regressed": vpr_regressed,
        "syntactic_pct": 100.0 * syn_v_p / syn_v_t,
        "tkqr_min": min(tkqrs),
        "tkqr_max": max(tkqrs),
        "ora_min": min(oras),
        "ora_max": max(oras),
    }


# ---------------------------------------------------------------------------
# Unified 13-Slide Model (11 Main S01–S11 + 2 Q&A Backup B1–B2)
# ---------------------------------------------------------------------------
@dataclass
class SlideSpec:
    slide_id: str
    page_label: str
    section: str
    script_heading: str
    title: str
    tag: str
    kind: str
    notes: str
    takeaway: str | None = None
    takeaway_accent: str = "blue"
    takeaway_bg: str = "slate_soft"
    image_file: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)


def build_slides_model(stats: dict[str, Any]) -> list[SlideSpec]:
    bm = stats["bm"]
    pooled = stats["pooled"]
    st_m = stats["st"]["by_model"]
    st_p = stats["st"]["pooled_clustered"]
    abl = stats["abl"]["overall"]

    clar_d = stats["clarify_micro_delta"]
    orch_d = stats["orchid_micro_delta"]
    spec_calls = stats["spec_calls_mean"]
    reas_mult = stats["overall_reas_mult"]
    tok_mult = stats["overall_tok_mult"]
    gpt_wall = bm["gpt-6-luna"]["overall"]["spec_driven"]["avg_wall_clock_sec"]
    haiku_wall = bm["claude-haiku-5.5"]["overall"]["spec_driven"]["avg_wall_clock_sec"]
    glm_wall = bm["glm-5.3-flash"]["overall"]["spec_driven"]["avg_wall_clock_sec"]
    co_pass = abl["clarify_only"]["pass1_pct"]
    vpr_pass = abl["vibe_plan_repair"]["pass1_pct"]

    # Dynamic S04 Full Main-Experiment Table (4 rows × 8 columns)
    model_labels = [
        ("claude-haiku-5.5", "Claude Haiku 5.5"),
        ("gpt-6-luna", "GPT-6-Luna"),
        ("glm-5.3-flash", "GLM-5.3-Flash"),
    ]
    s04_rows: list[dict[str, Any]] = []
    for key, label in model_labels:
        d = bm[key]
        s04_rows.append({
            "label": label,
            "is_summary": False,
            "cells": [
                (d["clarify"]["vibe_coding"]["pass1_pct"], d["clarify"]["vibe_coding"]["micro_cov_pct"], "neutral"),
                (
                    d["clarify"]["spec_driven"]["pass1_pct"],
                    d["clarify"]["spec_driven"]["micro_cov_pct"],
                    "pos" if d["clarify"]["spec_driven"]["pass1_pct"] > d["clarify"]["vibe_coding"]["pass1_pct"] else "neg",
                ),
                (d["orchid"]["vibe_coding"]["pass1_pct"], d["orchid"]["vibe_coding"]["micro_cov_pct"], "neutral"),
                (
                    d["orchid"]["spec_driven"]["pass1_pct"],
                    d["orchid"]["spec_driven"]["micro_cov_pct"],
                    "pos"
                    if d["orchid"]["spec_driven"]["pass1_pct"] > d["orchid"]["vibe_coding"]["pass1_pct"]
                    else "neg",
                ),
                (d["overall"]["vibe_coding"]["pass1_pct"], d["overall"]["vibe_coding"]["micro_cov_pct"], "neutral"),
                (
                    d["overall"]["spec_driven"]["pass1_pct"],
                    d["overall"]["spec_driven"]["micro_cov_pct"],
                    "pos"
                    if d["overall"]["spec_driven"]["pass1_pct"] > d["overall"]["vibe_coding"]["pass1_pct"]
                    else "neg",
                ),
                (d["overall"]["oracle_clear_spec"]["pass1_pct"], d["overall"]["oracle_clear_spec"]["micro_cov_pct"], "ref"),
            ],
        })

    # Pooled summary row
    s04_rows.append({
        "label": "三模型汇总（360 次）",
        "is_summary": True,
        "cells": [
            (pooled["clarify"]["vibe_coding"]["pass1_pct"], pooled["clarify"]["vibe_coding"]["micro_pct"], "neutral"),
            (pooled["clarify"]["spec_driven"]["pass1_pct"], pooled["clarify"]["spec_driven"]["micro_pct"], "pos_strong"),
            (pooled["orchid"]["vibe_coding"]["pass1_pct"], pooled["orchid"]["vibe_coding"]["micro_pct"], "neutral"),
            (pooled["orchid"]["spec_driven"]["pass1_pct"], pooled["orchid"]["spec_driven"]["micro_pct"], "neg_strong"),
            (pooled["overall"]["vibe_coding"]["pass1_pct"], pooled["overall"]["vibe_coding"]["micro_pct"], "neutral"),
            (pooled["overall"]["spec_driven"]["pass1_pct"], pooled["overall"]["spec_driven"]["micro_pct"], "pos_strong"),
            (pooled["overall"]["oracle_clear_spec"]["pass1_pct"], pooled["overall"]["oracle_clear_spec"]["micro_pct"], "ref"),
        ],
    })

    # Dynamic B1 Statistical Table & CIs (live from metrics_summary.json)
    def _fmt_p(p: float) -> str:
        return "1.00" if p >= 0.999 else f".{int(round(p * 1000)):03d}"

    def _fmt_delta(d: float) -> str:
        return f"+{d:.1f}pp" if d > 0 else f"{d:.1f}pp"

    b1_rows = [
        [
            "Haiku · 全量 (40)",
            f"{bm['claude-haiku-5.5']['overall']['vibe_coding']['pass1_pct']:.1f}% ({bm['claude-haiku-5.5']['overall']['vibe_coding']['micro_cov_pct']:.1f})",
            f"{bm['claude-haiku-5.5']['overall']['spec_driven']['pass1_pct']:.1f}% ({bm['claude-haiku-5.5']['overall']['spec_driven']['micro_cov_pct']:.1f})",
            f"{_fmt_delta(bm['claude-haiku-5.5']['overall']['spec_driven']['pass1_pct'] - bm['claude-haiku-5.5']['overall']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_m['claude-haiku-5.5']['overall']['exact_mcnemar_p'])})",
            f"{bm['claude-haiku-5.5']['overall']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
        [
            "GPT-6 · 全量 (40)",
            f"{bm['gpt-6-luna']['overall']['vibe_coding']['pass1_pct']:.1f}% ({bm['gpt-6-luna']['overall']['vibe_coding']['micro_cov_pct']:.1f})",
            f"{bm['gpt-6-luna']['overall']['spec_driven']['pass1_pct']:.1f}% ({bm['gpt-6-luna']['overall']['spec_driven']['micro_cov_pct']:.1f})",
            f"{_fmt_delta(bm['gpt-6-luna']['overall']['spec_driven']['pass1_pct'] - bm['gpt-6-luna']['overall']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_m['gpt-6-luna']['overall']['exact_mcnemar_p'])})",
            f"{bm['gpt-6-luna']['overall']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
        [
            "GLM · 全量 (40)",
            f"{bm['glm-5.3-flash']['overall']['vibe_coding']['pass1_pct']:.1f}% ({bm['glm-5.3-flash']['overall']['vibe_coding']['micro_cov_pct']:.1f})",
            f"{bm['glm-5.3-flash']['overall']['spec_driven']['pass1_pct']:.1f}% ({bm['glm-5.3-flash']['overall']['spec_driven']['micro_cov_pct']:.1f})",
            f"{_fmt_delta(bm['glm-5.3-flash']['overall']['spec_driven']['pass1_pct'] - bm['glm-5.3-flash']['overall']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_m['glm-5.3-flash']['overall']['exact_mcnemar_p'])})",
            f"{bm['glm-5.3-flash']['overall']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
        [
            "汇总 · Clarify (72)",
            f"{pooled['clarify']['vibe_coding']['pass1_pct']:.1f}% ({pooled['clarify']['vibe_coding']['micro_pct']:.1f})",
            f"{pooled['clarify']['spec_driven']['pass1_pct']:.1f}% ({pooled['clarify']['spec_driven']['micro_pct']:.1f})",
            f"{_fmt_delta(pooled['clarify']['spec_driven']['pass1_pct'] - pooled['clarify']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_p['clarify']['exact_sign_flip_p'])})",
            f"{pooled['clarify']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
        [
            "汇总 · Orchid (48)",
            f"{pooled['orchid']['vibe_coding']['pass1_pct']:.1f}% ({pooled['orchid']['vibe_coding']['micro_pct']:.1f})",
            f"{pooled['orchid']['spec_driven']['pass1_pct']:.1f}% ({pooled['orchid']['spec_driven']['micro_pct']:.1f})",
            f"{_fmt_delta(pooled['orchid']['spec_driven']['pass1_pct'] - pooled['orchid']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_p['orchid']['exact_sign_flip_p'])})",
            f"{pooled['orchid']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
        [
            "汇总 · 全量 (120)",
            f"{pooled['overall']['vibe_coding']['pass1_pct']:.1f}% ({pooled['overall']['vibe_coding']['micro_pct']:.1f})",
            f"{pooled['overall']['spec_driven']['pass1_pct']:.1f}% ({pooled['overall']['spec_driven']['micro_pct']:.1f})",
            f"{_fmt_delta(pooled['overall']['spec_driven']['pass1_pct'] - pooled['overall']['vibe_coding']['pass1_pct'])} (p={_fmt_p(st_p['overall']['exact_sign_flip_p'])})",
            f"{pooled['overall']['oracle_clear_spec']['pass1_pct']:.1f}%",
        ],
    ]

    ci_c_mi = st_p["clarify"]["micro_delta_ci95_pp"]
    ci_c_ma = st_p["clarify"]["macro_delta_ci95_pp"]
    ci_o_mi = st_p["orchid"]["micro_delta_ci95_pp"]
    ci_o_ma = st_p["orchid"]["macro_delta_ci95_pp"]
    ci_a_mi = st_p["overall"]["micro_delta_ci95_pp"]
    ci_a_ma = st_p["overall"]["macro_delta_ci95_pp"]

    slides: list[SlideSpec] = [
        # -------------------------------------------------------------------
        # S01 · 极简学术封面
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S01",
            page_label="01 / 11",
            section="Part 1",
            script_heading="Slide 01 · 开场与研究切入点",
            title="Spec or Vibe?",
            tag="智能软件工程 · Track 1",
            kind="cover",
            notes=(
                "老师、同学们好。我们组汇报的题目是 Spec or Vibe，成员有唐楚惟、张成和张恺桐。"
                "平时写代码遇到需求说不清时，我们通过受控实验和步骤拆解，一方面检验规范流程在不同场景下的效果和开销，"
                "另一方面弄清楚它的失效边界，以及真正起作用的是哪一步。"
            ),
            payload={
                "eyebrow": "智能软件工程 · Track 1",
                "subtitle": "需求规约驱动与模糊提示编程的跨模型实证研究",
                "subline": f"基于 {stats['total_runs_all']} 次云端受控实验与五步流程拆解",
                "team": "唐楚惟 · 张成 · 张恺桐",
            },
        ),
        # -------------------------------------------------------------------
        # S02 · 具体示例：直觉为何倾向规范流程
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S02",
            page_label="02 / 11",
            section="Part 1",
            script_heading="Slide 02 · 具体示例：直觉为何倾向规范流程",
            title="具体示例：需求少一个词，直接写代码为何会静默出错？",
            tag="问题引入",
            kind="s02_example",
            notes=(
                "先看屏幕上的这道题。原题判断数列是不是等比，题面漏掉了“等比”两个字，"
                "直接写代码时模型全都按等差写了。虽然代码不报错，能通过百分之八十的测试，"
                "但在真正区分等差和等比的测试上就会算错。动手前如果允许模型问一个问题，就能通过全部测试。"
                "因此，我们的直觉往往是规范流程优于直接写代码的 Vibe Coding。"
            ),
            payload={
                "problem": "在一道等比数列判断算法题（AtCoder abc390_b）中，原题要求判断数列是否为等比数列，但模糊题面删去了关键限定词**“等比（geometric）”**，只问数列是否为常见规律数列。",
                "left": {
                    "title": "直接写代码（Vibe Coding）",
                    "badge": "28 / 35（80%）",
                    "accent": "crimson",
                    "badge_bg": "crimson_badge",
                    "lead": "在缺少关键限定词的情况下，参与测试的**三家模型全部默认按等差数列**编写判断逻辑：",
                    "code": "d = a[1] - a[0]\nall(a[i] - a[i-1] == d for i in range(2, n))",
                    "consequence": "这段代码运行**不会报错**，且能通过 **80% 的官方测试**；但遇到真正区分等差与等比的样例（如 3、6、12、24、48）就会**静默算错**。",
                },
                "right": {
                    "title": "动手前先提问澄清",
                    "badge": "35 / 35（100%）",
                    "accent": "emerald",
                    "badge_bg": "emerald_badge",
                    "lead": "如果允许模型在写代码前先向需求方**提出一个澄清问题**，确认题面要求的是等比数列，逻辑就会完全修正：",
                    "code": "all(a[i+1] * a[0] == a[i] * a[1]\n    for i in range(1, n - 1))",
                    "consequence": "仅靠一次精准提问就消除了规则歧义，修正后的代码在全部官方隐藏测试中取得 **35 / 35（100%）满分**。",
                },
                "intuition": "直觉假设：**既然缺少条件容易导致代码静默写偏，那么加上提问、规约与自测修复的规范流程，通常应当优于直接写代码的 Vibe Coding。**",
            },
        ),
        # -------------------------------------------------------------------
        # S03 · 评测场景、三家模型与受控实验设计 (Left Chart + Right Reading Column)
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S03",
            page_label="03 / 11",
            section="Part 1",
            script_heading="Slide 03 · 评测场景、三家模型与受控实验设计",
            title="评测场景、三家模型与受控实验设计",
            tag="实验设计",
            kind="chart_narrative_s03",
            image_file="s03_study_design.png",
            notes=(
                "为了检验这种直觉是否总成立，我们选了两个数据集共四十道题。"
                "二十四道算法题少了关键规则，来自 ClarifyCodeBench，十六道函数题保留签名、"
                "去掉示例而且描述含糊，来自 Orchid，测了 Claude Haiku、GPT-6-Luna 和 GLM。"
                "主实验对比直接写代码的 Vibe，包含澄清、写规范、规划编码和自己写测试修复的五阶段 Spec，"
                "并用清晰原题区分题目太难还是需求不清。提问面对同一个不透露原题的模拟需求方，最后由官方隐藏测试评分。"
            ),
            payload={
                "panel_title": "实验设计与受控思路",
                "accent": "slate",
                "paragraphs": [
                    "为检验直觉是否总成立，我们选取 **40 道公开题**覆盖两类模糊场景：**24 道缺少关键规则的算法题**（ClarifyCodeBench），以及 **16 道保留签名、移除示例且措辞含糊的函数题**（Orchid）。",
                    "实验跨 **Claude Haiku、GPT-6-Luna 与 GLM** 三家云端模型，对比直接生成的 **Vibe**、**五阶段 Spec** 与**清晰原题对照**，后者用来区分题目太难还是需求不清。",
                    "提问环节由同一个**固定模拟需求方**按问作答、不泄原题；所有代码最终由 **933 个官方隐藏测试**统一评分。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S04 · 【新】主实验全量结果总览（360 次跨模型运行）
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S04",
            page_label="04 / 11",
            section="Part 1",
            script_heading="Slide 04 · 主实验全量结果总览",
            title=f"主实验全量结果总览（{stats['total_runs_main']} 次跨模型运行）",
            tag="结果总览",
            kind="s04_overview_table",
            notes=(
                "先看主实验全量总表，我们同时看整道题的任务通过率和单个测试用例通过率。"
                "整体来看，五阶段把测试用例通过率从百分之七十四点三升到了八十三点四，但拆开场景和模型后分化很明显。"
            ),
            payload={
                "subtitle": "下表展示三家模型在两类模糊场景与全量 40 题上的完整对比，每格上行为整题完全通过率（任务通过率），下行为全部官方测试的用例通过率。",
                "rows": s04_rows,
                "guide_title": "总表导读",
                "guide_paragraphs": [
                    (
                        f"从全量 40 题汇总来看，五阶段 Spec 流程整体带来一定收益，**任务通过率由 {pooled['overall']['vibe_coding']['pass1_pct']:.1f}% 升至 {pooled['overall']['spec_driven']['pass1_pct']:.1f}%**，"
                        f"**测试用例通过率由 {pooled['overall']['vibe_coding']['micro_pct']:.1f}% 升至 {pooled['overall']['spec_driven']['micro_pct']:.1f}%**，"
                        f"但仍明显低于清晰原题对照的 **{pooled['overall']['oracle_clear_spec']['pass1_pct']:.1f}% / {pooled['overall']['oracle_clear_spec']['micro_pct']:.1f}%**。"
                    ),
                    "然而，汇总均值掩盖了内部结构的显著分化；**一旦按模糊类型与模型厂商拆开观察，就会发现规范流程存在明确的失效边界与模型差异**，下面逐一展开三项核心发现。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S05 · 发现一：失效边界 (Top Takeaway + Left Chart + Right Reading Column)
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S05",
            page_label="05 / 11",
            section="Part 1",
            script_heading="Slide 05 · 发现一：失效边界",
            title="发现一：规范流程的效果取决于需求模糊的类型",
            tag="发现一 · 失效边界",
            kind="takeaway_chart_narrative",
            image_file="s05_failure_boundary.png",
            takeaway=(
                f"在缺少明确规则的场景中，五阶段规范流程**显著提升测试通过率（+{clar_d:.1f}pp）**；"
                f"但在仅措辞含糊的场景中，它**反而使测试通过率显著下降（{orch_d:.1f}pp）**。"
            ),
            takeaway_accent="blue",
            takeaway_bg="slate_soft",
            notes=(
                "看屏幕左边缺少规则的 ClarifyCodeBench，三个模型都有提升，任务通过率从大约百分之六十一升到七十二。"
                "虽然只有二十四道题还没到严格显著，但测试用例通过率从大约百分之七十四显著升到八十五，说明缺少规则时确实有效。"
                "但在右边措辞含糊的 Orchid 上，测试用例通过率反而从百分之八十显著降到了七十。"
                "也就是说，规范流程的效果明显取决于需求模糊的类型，在措辞含糊的场景下反而会拉低表现。"
            ),
            payload={
                "panel_title": "场景分化解读",
                "accent": "blue",
                "paragraphs": [
                    (
                        f"在缺少规则的 **ClarifyCodeBench** 上，三家模型启用五阶段流程后**全部提升**。"
                        f"尽管受限于每家 24 题，任务通过率（{pooled['clarify']['vibe_coding']['pass1_pct']:.1f}%→{pooled['clarify']['spec_driven']['pass1_pct']:.1f}%）未达严格显著，"
                        f"但**测试用例通过率从 {pooled['clarify']['vibe_coding']['micro_pct']:.1f}% 显著升至 {pooled['clarify']['spec_driven']['micro_pct']:.1f}%**。"
                    ),
                    (
                        f"相比之下，在措辞含糊的 **Orchid** 上方向正好相反：**任务通过率略降至 {pooled['orchid']['spec_driven']['pass1_pct']:.1f}%**，"
                        f"**测试用例通过率从 {pooled['orchid']['vibe_coding']['micro_pct']:.1f}% 显著下滑至 {pooled['orchid']['spec_driven']['micro_pct']:.1f}%**。"
                    ),
                    "可见规范流程并非在所有模糊需求下都更稳妥，**面对措辞宽松的任务时反而会拉低表现**。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S06 · 发现二（上）：同一流程下的三模型行为分化
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S06",
            page_label="06 / 11",
            section="Part 1",
            script_heading="Slide 06 · 发现二（上）：同一流程下的三模型行为分化",
            title="发现二（上）：同一套规范流程，三家模型的反应明显分化",
            tag="发现二 · 模型分化",
            kind="takeaway_chart_narrative",
            image_file="s06_model_divergence.png",
            takeaway="面对完全相同的五阶段规范流程，三家模型呈现出不同敏感度：**Haiku 两侧反差最大**，**GLM 相对稳健**，而 **GPT-6-Luna 是唯一总体任务下降的模型**。",
            takeaway_accent="orange",
            takeaway_bg="orange_soft",
            notes=(
                "看屏幕上的三模型对比，同样流程的反应分化很明显，这是第二项发现。"
                "Claude Haiku 在缺少规则时任务通过率提升最大，但在 Orchid 上测试用例通过率降得也最深。"
                "相比之下，GLM 在 Orchid 上测试通过率基本持平，任务通过率略有上升。"
                "而 GPT-6-Luna 退化最多，也是唯一总体任务通过率从百分之六十二点五降到百分之六十的模型，这也是后面重点拆解它的原因。"
            ),
            payload={
                "panel_title": "跨模型敏感度分析",
                "accent": "orange",
                "paragraphs": [
                    "**Claude Haiku 5.5** 在缺少规则时**任务通过率提升最大（+16.7pp）**；但在措辞含糊的 Orchid 上，它的**测试用例通过率降幅也最深（-14.7pp）**。",
                    "相比之下，**GLM-5.3-Flash** 更为稳健，在 Orchid 上**测试用例通过率基本持平**，**任务通过率还小幅回升（+6.2pp）**。",
                    "而 **GPT-6-Luna** 在五阶段下**退化题目最多（4 题）**，也是**唯一总体任务通过率略微下降**的模型（62.5%→60.0%），因此后半段我们重点拆解它的各个步骤。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S07 · 发现二（下）：多阶段调用与后台隐藏思考代价 (Part 1 → Part 2 中点)
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S07",
            page_label="07 / 11",
            section="Part 1",
            script_heading="Slide 07 · 发现二（下）：多阶段调用与后台隐藏思考代价",
            title="发现二（下）：多阶段调用叠加隐藏思考，资源开销显著放大",
            tag="发现二 · 隐性开销",
            kind="takeaway_chart_narrative",
            image_file="s07_hidden_reasoning_cost.png",
            takeaway=(
                f"五阶段流程平均每题调用模型 **{spec_calls:.1f} 次**，使后台**隐藏思考放大约 {reas_mult:.0f} 倍**；"
                f"叠加累积上下文后，**总 Token 达到直接写代码的 {tok_mult:.1f} 倍，耗时超过 4 倍**。"
            ),
            takeaway_accent="orange",
            takeaway_bg="orange_soft",
            notes=(
                "除了正确率，后台开销差距同样明显。大模型输出代码前会做内部推理，也就是隐藏思考过程。"
                "日志显示三个模型都消耗了大量隐藏思考，GPT-6-Luna 最轻最快约六十九秒，Claude Haiku 约七十八秒也有不少思考，"
                "GLM 最重超过一百六十秒。由于五阶段每题平均调用六次以上，隐藏思考放大约六倍，加上累积上下文，"
                "总 Token 达到十二倍多，耗时超过四倍。既然效果分化，开销又这么高，五个步骤里哪一步带来收益，哪一步引入风险呢？"
            ),
            payload={
                "panel_title": "隐性思考与开销机理",
                "accent": "orange",
                "paragraphs": [
                    "大模型在输出代码前，会在后台消耗大量内部推理 Token，即**隐藏思考过程**。运行日志表明，**三家云端模型均存在明显的后台思考**。",
                    f"三家耗时差异明显：**GPT-6-Luna 最轻最快（{gpt_wall:.1f} 秒）**，**Claude Haiku** 也含大量思考（**{haiku_wall:.1f} 秒**），**GLM** 思考最重（**{glm_wall:.1f} 秒**）。",
                    f"由于五阶段平均每题调用 **{spec_calls:.1f} 次**，每步都会重新思考，使**隐藏思考放大约 {reas_mult:.0f} 倍**；叠加累积上下文，**总 Token 达 {tok_mult:.1f} 倍、耗时超 4 倍**。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S08 · 发现三（上）：GPT-6-Luna 五种流程拆解对照
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S08",
            page_label="08 / 11",
            section="Part 2",
            script_heading="Slide 08 · 发现三（上）：GPT-6-Luna 五种流程拆解对照",
            title="发现三（上）：拆解五个步骤后，收益主要来自澄清而非自修",
            tag="发现三 · 步骤拆解",
            kind="takeaway_chart_narrative",
            image_file="s08_ablation_gpt.png",
            takeaway=(
                f"在 GPT-6-Luna 的 40 题对照中，**仅做提问澄清直出（{co_pass:.1f}%）**表现优于完整五阶段（60.0%），"
                f"且**仅耗约三分之一 Token、速度约两倍半**；跳过澄清直接自修则降至 **{vpr_pass:.1f}%**。"
            ),
            takeaway_accent="emerald",
            takeaway_bg="emerald_soft",
            notes=(
                "正因为 GPT-6-Luna 受拖累最明显，我们在它的四十道题上拆开五个步骤，对比了五种流程，大家看屏幕。"
                "从任务通过率看，清晰原题是百分之八十。模糊需求里，直接写代码是百分之六十二点五，完整五阶段反而降到百分之六十。"
                "相比之下，先提问澄清再直接写代码最好，达到百分之六十五，只用约三分之一 Token，速度大约是原来的两倍半。"
                "在 Orchid 上，它没拉低测试通过率，只是完全通过的题数比直接写代码少了一道。"
                "相反，跳过澄清直接规划修复降到百分之五十二点五，一道错题都没修好，还改错了原本做对的四道题。"
            ),
            payload={
                "panel_title": "五臂步骤拆解解读",
                "accent": "emerald",
                "paragraphs": [
                    "我们在受拖累最明显的 **GPT-6-Luna** 上拆解了五种流程。相比清晰原题 **80.0%** 的上限，模糊输入下直接写代码为 **62.5%**，完整五阶段反而降至 **60.0%**。",
                    f"只保留**前置提问澄清**并直接编码表现最好，达到 **{co_pass:.1f}%**，且**仅耗约三分之一 Token、速度约两倍半**；在 Orchid 上也稳住了测试通过率（75.8%），仅任务数比直接写代码少 1 题。",
                    f"相反，**跳过澄清直接规划与自修**会降至 **{vpr_pass:.1f}%**，四十道题里**一道错题都没修好，反而改错了原本正确的 {stats['vpr_regressed']} 道题**。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S09 · 发现三（下）：缺少外部权威测试引发的两类代码失误
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S09",
            page_label="09 / 11",
            section="Part 2",
            script_heading="Slide 09 · 发现三（下）：缺少外部权威测试引发的两类代码失误",
            title="发现三（下）：缺少外部权威测试，是自动修复改错代码的共同根因",
            tag="发现三 · 失败机理",
            kind="s09_mechanisms",
            takeaway="当流程**缺少外部权威测试**作为校验依据时，多轮自测与修复要么将错误理解固定下来（**自测回音室**），要么凭空写死多余的输入限制（**过度约束**）。",
            takeaway_accent="crimson",
            takeaway_bg="crimson_soft",
            notes=(
                "为什么加上规划和自动修复，有时候反而会把代码改错呢？从轨迹看，共同原因都是缺少外部权威测试。"
                "第一种情况，模型按错误理解写代码，又按同样理解写测试，这就是自测回音室。"
                "像开头数列题，自己写的等差测试全部通过，就发现不了逻辑错了。"
                "第二种情况，模型加上了多余的严格检查，也就是过度约束。在 Orchid 一道函数题里，"
                "直接写代码和提问澄清都能通过全部测试。但在没有澄清的自动修复里，测试传入字母列表，"
                "模型却要求输入必须是整数并抛出类型异常，一个都没通过。类似地，Claude Haiku 在完整规范流程里，"
                "也把没写清的输入写死成扁平序列，遇到嵌套输入直接报了类型错误。"
            ),
            payload={
                "left": {
                    "title": "机理一 · 自测回音室",
                    "accent": "orange",
                    "lead": "回到开头的等比数列判断算法题（AtCoder abc390_b），在没有提问澄清的情况下，**GPT-6-Luna** 按等差假设写完代码，又按**同样的等差假设**编写验收测试：",
                    "code": '# 模型按等差假设自写的验收测试（真实轨迹）\n("5\\n1 4 7 10 13\\n", "Yes")  # 等差数列\n("4\\n1 2 4 7\\n",     "No")   # 差值不等\n# 运行结果：模型自测全部通过，未触发告警',
                    "note_bg": "crimson_soft",
                    "note_title": "真实后果：",
                    "note_body": "尽管模型**自测全部通过**，但在真正区分等差与等比的官方测试中依然只拿到 **28 / 35**。没有外部测试校验时，自测循环无法发现前提已经偏离。",
                },
                "right": {
                    "title": "机理二 · 过度约束",
                    "accent": "crimson",
                    "lead": "在 Orchid 的一道函数题（BigCodeBench_2）中，直接写代码与提问澄清都能通过全部 5 个测试；但官方测试实际传入的是**字母列表**，无澄清自动修复却强行加入整数校验：",
                    "code": 'if type(LETTERS) is not int:\n    raise TypeError("must be an int.")\n# 官方测试传入字母列表 -> 0 / 5 全部失败',
                    "note_bg": "slate_soft",
                    "note_title": "Claude Haiku 的同类现象（BigCodeBench_8 与 10）：",
                    "note_body": "在完整规范流程里把未写清的输入结构**写死成了扁平序列**，遇到官方测试的嵌套元组输入时直接抛出类型错误（**7/7 降至 1/7，6/6 降至 1/6**）。",
                },
            },
        ),
        # -------------------------------------------------------------------
        # S10 · 基础结论、核心发现与研究边界 (Reading-Rich Academic Summary)
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S10",
            page_label="10 / 11",
            section="Part 2",
            script_heading="Slide 10 · 基础结论、核心发现与研究边界",
            title="基础结论、核心发现与研究边界",
            tag="研究总结",
            kind="s10_summary",
            notes=(
                "总体来看，规范流程并不是无条件优于直接写代码，效果取决于模糊类型、模型特性和有没有外部测试。"
                "五阶段在缺少规则时有效，在措辞含糊时会拉低测试通过率。三家模型反应分化，多阶段把隐藏思考放大约六倍，"
                "总 Token 超过十二倍。在 GPT-6-Luna 拆解里，收益主要来自提问澄清，无外部测试的自测修复容易改错代码。"
                "因此需求不清先做轻量澄清更稳，成本更低，完整规范和修复适合已有验收测试或严格接口约束的场景。"
                "研究也有局限，四十道题都是单文件或单模块，拆解只在 GPT-6-Luna 完成，单模型样本量有限。"
            ),
            payload={
                "core_conclusion": "**基础结论：**规范流程并不是无条件优于直接写代码；它的实际效果取决于**需求模糊的类型**、**不同模型的行为特性**，以及开发过程中**是否存在可靠的外部权威测试**。",
                "discoveries": [
                    {
                        "badge": "发现一 · 失效边界",
                        "badge_bg": "emerald_soft",
                        "badge_fg": "emerald",
                        "text": (
                            f"在明确缺少关键规则的场景中，五阶段规范流程确实有效，能够**将测试用例通过率显著提升 {clar_d:.1f} 个百分点**；"
                            f"但在保留函数签名、仅措辞含糊的 Orchid 上，它反而使**测试用例通过率显著下降 {abs(orch_d):.1f} 个百分点**。"
                        ),
                    },
                    {
                        "badge": "发现二 · 模型与开销",
                        "badge_bg": "orange_soft",
                        "badge_fg": "orange",
                        "text": (
                            f"面对同一套流程，三家模型反应明显分化：**Haiku 两类场景反差最大**，**GLM 相对稳健**，**GPT-6-Luna 是唯一总体任务微降的模型**。"
                            f"同时，平均 **{spec_calls:.1f} 次**调用使**隐藏思考放大约 {reas_mult:.0f} 倍**，**总 Token 达 {tok_mult:.1f} 倍、耗时超 4 倍**。"
                        ),
                    },
                    {
                        "badge": "发现三 · 拆解与根因",
                        "badge_bg": "blue_soft",
                        "badge_fg": "blue",
                        "text": (
                            f"在 GPT-6-Luna 的拆解中，**收益主要来自前置的提问澄清**（{co_pass:.1f}%，约三分之一 Token、约两倍半速度）；"
                            "一旦缺少外部权威测试，自动修复容易落入**自测回音室**或引入**过度约束**，反而改错原本正确的代码。"
                        ),
                    },
                ],
                "implications": [
                    "面对需求不清晰的任务，**优先通过一两个精准问题澄清关键约束**，通常比直接套用重型流程更稳妥、成本也更低。",
                    "完整的规范文档与自动修复，**更适合已有可靠验收测试，或需要严格接口约束的复杂场景**。",
                ],
                "boundaries": [
                    "本次评测的 **40 道题均为单文件算法或单模块函数**，尚未覆盖跨文件重构与大型代码仓库协作。",
                    "五种流程拆解目前**仅在 GPT-6-Luna 上完成**，单模型任务样本量有限，后续计划扩展至其余模型。",
                ],
            },
        ),
        # -------------------------------------------------------------------
        # S11 · 【新】小组分工与致谢 (Strictly Judge-Facing — Zero Repro/Portal/CLI Clutter)
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="S11",
            page_label="11 / 11",
            section="Part 2",
            script_heading="Slide 11 · 小组分工与致谢",
            title="小组分工与致谢",
            tag="分工与致谢",
            kind="s11_team_thanks",
            notes="最后是我们小组的分工，三位同学分别负责实验设计、数据评测与案例分析。感谢老师和同学，欢迎提问指正。",
            payload={
                "headers": ["成员", "核心角色", "主要研究与分析工作", "贡献占比"],
                "rows": [
                    [
                        "唐楚惟（组长）",
                        "实验设计与整体统筹",
                        "负责提出研究问题并设计**受控对比与五步拆解实验方案**，制定**零泄漏模拟需求方协议**，统筹跨模型云端实验执行、整体分析框架与主报告定稿。",
                        "35%",
                    ],
                    [
                        "张成",
                        "数据构建、评测与可视化",
                        "负责调研并抽样构建 **ClarifyCodeBench 与 Orchid 双赛道评测集**，搭建隔离评测环境并核验 **933 个官方隐藏测试**的判题准确性，完成统计检验与核心图表绘制。",
                        "35%",
                    ],
                    [
                        "张恺桐",
                        "轨迹归因与汇报呈现",
                        "负责逐题审查三家模型的**代码生成轨迹与退化案例**，提炼自测回音室与过度约束两类失败机理，整理云端资源开销统计，并负责汇报幻灯片与讲稿打磨。",
                        "30%",
                    ],
                ],
                "thanks_title": "感谢各位老师与同学的聆听",
                "thanks_sub": "欢迎批评指正与提问交流",
                "thanks_team": "汇报小组：唐楚惟 · 张成 · 张恺桐",
            },
        ),
        # -------------------------------------------------------------------
        # B1 · 备用页 B1：统计检验细节与 8 类需求歧义子类细分
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="B1",
            page_label="备用页 B1",
            section="Backup",
            script_heading="备用页 B1 · 统计检验细节与 8 类需求歧义子类细分",
            title="备用页 B1：统计检验细节与 8 类需求歧义子类细分",
            tag="备用页 B1 · 统计检验",
            kind="b1_stats",
            image_file="b1_ambiguity_subtypes.png",
            notes=(
                "【Q&A 备用参考 · 统计检验与子类细分】"
                f"全部 120 组配对汇总下，ClarifyCodeBench 任务通过率由 {pooled['clarify']['vibe_coding']['pass1_pct']:.1f}% 升至 {pooled['clarify']['spec_driven']['pass1_pct']:.1f}%（聚类精确符号翻转 p={st_p['clarify']['exact_sign_flip_p']:.4f}），"
                f"Micro 与 Macro 用例通过率 95% 聚类 Bootstrap CI 分别为 [{ci_c_mi[0]:+.2f}, {ci_c_mi[1]:+.2f}] 与 [{ci_c_ma[0]:+.2f}, {ci_c_ma[1]:+.2f}]，达到统计显著；"
                f"Orchid 赛道 Micro CI 为 [{ci_o_mi[0]:+.2f}, {ci_o_mi[1]:+.2f}]、Macro CI 为 [{ci_o_ma[0]:+.2f}, {ci_o_ma[1]:+.2f}]，严格为负。"
                f"按逐用例精确集合交集统计，五阶段共挽回 {stats['recovered_total']}/{stats['defects_total']}（{stats['recovered_pct']:.1f}%）个纯歧义失败用例，"
                f"新增通过 +{stats['new_pass_total']}、退化 -{stats['regressed_total']}，净增 +{stats['net_delta_total']} 例。"
                f"右侧展示全部 8 类歧义子类的 Micro 变化，术语定义与输出格式增益最高，Orchid 中句法歧义持平于 {stats['syntactic_pct']:.1f}%，其余三类显著回落。"
            ),
            payload={
                "headers": ["模型 / 赛道", "Vibe (Micro)", "Spec (Micro)", "Δ任务 (Exact p)", "Clear"],
                "rows": b1_rows,
                "ci_lines": [
                    f"**Clarify 95% CI**：Micro [{ci_c_mi[0]:+.2f}, {ci_c_mi[1]:+.2f}]; Macro [{ci_c_ma[0]:+.2f}, {ci_c_ma[1]:+.2f}]（显著提升）",
                    f"**Orchid 95% CI**：Micro [{ci_o_mi[0]:+.2f}, {ci_o_mi[1]:+.2f}]; Macro [{ci_o_ma[0]:+.2f}, {ci_o_ma[1]:+.2f}]（显著下降）",
                    f"**全量 95% CI（聚类）**：Micro [{ci_a_mi[0]:+.2f}, {ci_a_mi[1]:+.2f}]; Macro [{ci_a_ma[0]:+.2f}, {ci_a_ma[1]:+.2f}]",
                    (
                        f"**逐用例精确集合交集**：共挽回 **{stats['recovered_total']} / {stats['defects_total']}（{stats['recovered_pct']:.1f}%）** 纯歧义失败用例；"
                        f"新增通过 **+{stats['new_pass_total']}**、退化 **-{stats['regressed_total']}**，净增 **+{stats['net_delta_total']} 例**。"
                    ),
                ],
                "img_caption": "图 B1：8 类需求歧义子类下，五阶段流程相对直接生成的测试用例通过率变化",
            },
        ),
        # -------------------------------------------------------------------
        # B2 · 备用页 B2：零泄漏提问质量与评测控制说明
        # -------------------------------------------------------------------
        SlideSpec(
            slide_id="B2",
            page_label="备用页 B2",
            section="Backup",
            script_heading="备用页 B2 · 零泄漏提问质量与评测控制说明",
            title="备用页 B2：零泄漏提问质量与评测控制说明",
            tag="备用页 B2 · 方法控制",
            kind="b2_methods",
            image_file="b2_tkqr_ora.png",
            notes=(
                "【Q&A 备用参考 · 方法控制与评测说明】"
                f"第一，模拟需求方采用固定 Claude Haiku 512-Token 三票多数表决机制，未提及信息严格拒答，"
                f"三模型 TKQR 达到 {stats['tkqr_min']:.3f}–{stats['tkqr_max']:.3f}、ORA 达到 {stats['ora_min']:.3f}–{stats['ora_max']:.3f}。"
                f"第二，第五阶段最多两轮修复共触发 {stats['stage5_triggered']}/120 次，修好 5 题、改错 2 题，净增 +3 题（两起改错均发生在 GPT-6-Luna）。"
                "第三，剔除 3 条早期未重跑 GLM 轨迹后，Clarify Micro CI 为 [+2.50, +21.99]、Orchid Micro CI 为 [-17.63, -0.41]，全部显著结论严格不变。"
                "第四，补齐浮点容差并隔离脏用例，确保 933 个测试点口径一致；GPT-6-Luna 在 BigCodeBench_0 上的失败系自修阶段改用随机打乱触发测试桩循环超时；"
                "只做澄清的算力口径仍为约三分之一 Token（账单差异源于云端套餐对 GPT 本体免计费、仅计费模拟需求方 Token）。"
            ),
            payload={
                "img_caption": "图 B2：零泄漏三票表决裁判下，三家模型的提问命中率（TKQR）与回答覆盖率（ORA）",
                "items": [
                    f"**1. 零泄漏提问控制：**模拟需求方采用固定的三票多数表决机制，遇到题面未提及的信息严格拒答；三家模型的提问命中率达到 **{stats['tkqr_min']:.3f}–{stats['tkqr_max']:.3f}**，回答覆盖率稳定在 **{stats['ora_min']:.3f}–{stats['ora_max']:.3f}**。",
                    f"**2. 第五阶段自修触发核查：**在 120 组五阶段运行中，共有 **{stats['stage5_triggered']} 次**触发最多两轮的自动修复，最终修好 5 题、改错 2 题，净增仅 **+3 题**（两起改错均发生在 **GPT-6-Luna**）。",
                    "**3. 轨迹版本敏感性检验：**剔除 3 条早期未重跑的 GLM 轨迹后，Clarify 测试通过率 95% CI 为 **[+2.50, +21.99]**，Orchid 为 **[-17.63, -0.41]**，全部显著结论保持严格不变。",
                    "**4. 评测细节与异常案例说明：**统一补齐浮点容差并隔离脏用例，确保 933 个测试点口径一致；**GPT-6-Luna** 在 BigCodeBench_0 上的超时失败系自修阶段改用随机打乱触发测试桩循环所致；只做澄清在算力口径上仅耗约三分之一 Token（账单差异系云端套餐对 GPT 本体免计费所致）。",
                ],
            },
        ),
    ]
    return slides


# ---------------------------------------------------------------------------
# PPTX Low-Level Helpers (Zero Shadows, Explicit Alignment, YaHei EA + Kinsoku)
# ---------------------------------------------------------------------------
def _no_shadow(shape) -> None:
    try:
        shape.shadow.inherit = False
    except NotImplementedError:
        pass


def _set_p_kinsoku(p) -> None:
    pPr = p._p.get_or_add_pPr()
    pPr.set("eaLnBrk", "1")
    pPr.set("hangingPunct", "1")


def _set_run_font(
    run,
    font_name: str,
    size_pt: float,
    color_name: str,
    bold: bool = False,
) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = rgb(color_name)
    rPr = run._r.get_or_add_rPr()
    rPr.set("lang", "zh-CN")
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", font_name)


def _set_slide_bg(slide, color_name: str) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color_name)


def _add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: str | None = None,
    border_color: str | None = None,
    border_pt: float = 1.0,
    rounded: bool = False,
    radius: float = 0.04,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    _no_shadow(sh)
    if rounded and len(sh.adjustments) > 0:
        sh.adjustments[0] = radius
    if fill_color is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill_color)
    else:
        sh.fill.background()
    if border_color is not None:
        sh.line.color.rgb = rgb(border_color)
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh


def _add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    *,
    font_name: str = FONT_MAIN,
    size_pt: float = 15.0,
    color: str = "ink",
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.24,
    margin_lr: float = 0.0,
    margin_tb: float = 0.0,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    _no_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    if text:
        for idx, ln in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            r = p.add_run()
            r.text = ln
            _set_run_font(r, font_name, size_pt, color, bold=bold)
    return tb


def _add_md_paragraph(
    tf,
    md_text: str,
    *,
    first: bool = False,
    size_pt: float = 14.0,
    body_color: str = "body",
    bold_color: str = "ink",
    prefix: tuple[str, bool, str] | None = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.35,
    space_after_pt: float = 8.0,
) -> None:
    """Add a paragraph supporting **bold** rich-text spans."""
    lines = md_text.split("\n")
    for li, ln in enumerate(lines):
        p = tf.paragraphs[0] if (first and li == 0) else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after_pt if li == len(lines) - 1 else 2.0)
        if li == 0 and prefix is not None:
            r0 = p.add_run()
            r0.text = prefix[0]
            _set_run_font(r0, FONT_MAIN, size_pt, prefix[2], bold=prefix[1])
        for seg, is_bold in parse_bold_runs(ln):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            _set_run_font(r, FONT_MAIN, size_pt, bold_color if is_bold else body_color, bold=is_bold)


def _add_picture_exact(slide, img_path: Path, x: float, y: float, w: float, h: float) -> None:
    pic = slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    _no_shadow(pic)


def _set_cell_borders(cell, border_color_hex: str = "E2E8F0", width_emu: int = 9525, bottom_only: bool = False) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    sides = ("lnB",) if bottom_only else ("lnL", "lnR", "lnT", "lnB")
    for side in ("lnL", "lnR", "lnT", "lnB"):
        existing = tcPr.find(qn(f"a:{side}"))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(f"a:{side}")
        if side in sides:
            ln.set("w", str(width_emu))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            sf = OxmlElement("a:solidFill")
            clr = OxmlElement("a:srgbClr")
            clr.set("val", border_color_hex)
            sf.append(clr)
            ln.append(sf)
        else:
            ln.append(OxmlElement("a:noFill"))
        tcPr.append(ln)


def _title_pt(title: str) -> float:
    n = len(title)
    if n <= 22:
        return 26.0
    if n <= 25:
        return 25.0
    if n <= 27:
        return 24.0
    return 23.0


def _add_header_footer(slide, spec: SlideSpec) -> None:
    _set_slide_bg(slide, "ivory")

    pill_w = 2.18 if len(spec.tag) >= 10 else 1.88
    pill_x = 12.77 - pill_w
    title_w = pill_x - 0.56 - 0.16

    _add_textbox(
        slide, 0.56, 0.22, title_w, 0.62, spec.title,
        size_pt=_title_pt(spec.title), color="ink", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )

    pill = _add_rect(slide, pill_x, 0.34, pill_w, 0.38, fill_color="pill_bg", rounded=True, radius=0.45)
    ptf = pill.text_frame
    ptf.word_wrap = False
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    ptf.margin_left = ptf.margin_right = Inches(0.06)
    ptf.margin_top = ptf.margin_bottom = 0
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = spec.tag
    _set_run_font(pr, FONT_MAIN, 11.0, "pill_text", bold=True)

    _add_rect(slide, 0.56, 0.94, 12.21, 0.015, fill_color="border")
    _add_rect(slide, 0.56, 7.02, 12.21, 0.014, fill_color="border")

    _add_textbox(
        slide, 0.56, 7.09, 8.60, 0.30, "Spec or Vibe? · 跨模型受控实验汇报",
        size_pt=10.5, color="muted", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 9.60, 7.09, 3.17, 0.30, spec.page_label,
        size_pt=10.5, color="muted", align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE,
    )


def _add_takeaway_banner(
    slide,
    md_text: str,
    accent: str,
    bg: str,
    y: float = 1.08,
    h: float = 0.66,
    size_pt: float = 14.5,
) -> None:
    _add_rect(slide, 0.56, y, 12.21, h, fill_color=bg, border_color="border", border_pt=0.75)
    _add_rect(slide, 0.56, y, 0.07, h, fill_color=accent)
    tb = _add_textbox(slide, 0.80, y + 0.04, 11.82, h - 0.08, valign=MSO_ANCHOR.MIDDLE)
    _add_md_paragraph(
        tb.text_frame, md_text, first=True, size_pt=size_pt,
        body_color="ink", bold_color=accent if accent != "slate" else "ink",
        align=PP_ALIGN.LEFT, line_spacing=1.24, space_after_pt=0.0,
    )


def _add_reading_column(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    accent: str,
    paragraphs: list[str],
    size_pt: float = 13.8,
) -> None:
    _add_rect(slide, x, y, w, h, fill_color="white", border_color="border", border_pt=1.0)
    _add_rect(slide, x, y, 0.06, h, fill_color=accent)

    # Subtle editorial kicker + hairline
    _add_textbox(
        slide, x + 0.24, y + 0.16, w - 0.42, 0.36, title,
        size_pt=13.5, color=accent if accent != "slate" else "body", bold=True,
        align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_rect(slide, x + 0.24, y + 0.58, w - 0.48, 0.012, fill_color="border")

    tb = _add_textbox(slide, x + 0.24, y + 0.72, w - 0.46, h - 0.88, valign=MSO_ANCHOR.TOP)
    for idx, para in enumerate(paragraphs):
        _add_md_paragraph(
            tb.text_frame, para, first=(idx == 0), size_pt=size_pt,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT,
            line_spacing=1.38, space_after_pt=11.0 if idx < len(paragraphs) - 1 else 0.0,
        )


# ---------------------------------------------------------------------------
# PPTX Slide Renderers (All 13 Slides)
# ---------------------------------------------------------------------------
def _render_pptx_cover(slide, spec: SlideSpec) -> None:
    _set_slide_bg(slide, "cover")
    p = spec.payload

    _add_rect(slide, 0.96, 1.56, 0.065, 4.30, fill_color="emerald_bright")
    _add_textbox(
        slide, 1.34, 1.58, 9.60, 0.42, p["eyebrow"],
        size_pt=15.0, color="emerald_bright", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 1.34, 2.12, 10.80, 1.10, spec.title,
        size_pt=54.0, color="white", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 1.34, 3.30, 10.80, 0.68, p["subtitle"],
        size_pt=26.0, color="cover_sub", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_rect(slide, 1.34, 4.20, 2.40, 0.024, fill_color="slate")
    _add_textbox(
        slide, 1.34, 4.46, 10.80, 0.48, p["subline"],
        size_pt=17.0, color="cover_muted", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 1.34, 5.28, 10.80, 0.52, f"汇报成员：{p['team']}",
        size_pt=18.5, color="white", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 10.40, 6.94, 2.37, 0.30, spec.page_label,
        size_pt=10.5, color="muted", align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE,
    )


def _render_pptx_s02(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload

    # Top Problem Strip
    _add_rect(slide, 0.56, 1.10, 12.21, 0.78, fill_color="slate_soft", border_color="border", border_pt=0.75)
    _add_rect(slide, 0.56, 1.10, 0.07, 0.78, fill_color="slate")
    tb_top = _add_textbox(slide, 0.80, 1.14, 11.82, 0.70, valign=MSO_ANCHOR.MIDDLE)
    _add_md_paragraph(
        tb_top.text_frame, p["problem"], first=True, size_pt=14.5,
        body_color="body", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.28, space_after_pt=0.0,
    )

    # Two Editorial Columns
    for col_x, col_key in ((0.56, "left"), (6.85, "right")):
        c = p[col_key]
        col_w, col_y, col_h = 5.92, 2.04, 3.88
        _add_rect(slide, col_x, col_y, col_w, col_h, fill_color="white", border_color="border", border_pt=1.0)
        _add_rect(slide, col_x, col_y, 0.07, col_h, fill_color=c["accent"])

        _add_textbox(
            slide, col_x + 0.24, col_y + 0.16, 3.70, 0.44, c["title"],
            size_pt=18.0, color=c["accent"], bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
        )
        badge = _add_rect(
            slide, col_x + 4.02, col_y + 0.20, 1.70, 0.36, fill_color=c["badge_bg"], rounded=True, radius=0.45,
        )
        btf = badge.text_frame
        btf.vertical_anchor = MSO_ANCHOR.MIDDLE
        btf.margin_left = btf.margin_right = Inches(0.04)
        btf.margin_top = btf.margin_bottom = 0
        bp = btf.paragraphs[0]
        bp.alignment = PP_ALIGN.CENTER
        br = bp.add_run()
        br.text = c["badge"]
        _set_run_font(br, FONT_MAIN, 12.0, c["accent"], bold=True)

        tb_lead = _add_textbox(slide, col_x + 0.24, col_y + 0.70, col_w - 0.44, 0.76, valign=MSO_ANCHOR.MIDDLE)
        _add_md_paragraph(
            tb_lead.text_frame, c["lead"], first=True, size_pt=14.5,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.30, space_after_pt=0.0,
        )

        _add_rect(slide, col_x + 0.24, col_y + 1.56, col_w - 0.44, 0.96, fill_color="code_bg", border_color="border_strong", border_pt=0.75)
        _add_textbox(
            slide, col_x + 0.38, col_y + 1.62, col_w - 0.72, 0.84, c["code"],
            font_name=FONT_CODE, size_pt=14.5, color="ink", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.28,
        )

        tb_con = _add_textbox(slide, col_x + 0.24, col_y + 2.66, col_w - 0.44, 1.08, valign=MSO_ANCHOR.MIDDLE)
        _add_md_paragraph(
            tb_con.text_frame, c["consequence"], first=True, size_pt=14.5,
            body_color="body", bold_color=c["accent"], align=PP_ALIGN.LEFT, line_spacing=1.32, space_after_pt=0.0,
        )

    # Bottom Intuition Strip
    _add_rect(slide, 0.56, 6.08, 12.21, 0.76, fill_color="blue_soft", border_color="border", border_pt=0.75)
    _add_rect(slide, 0.56, 6.08, 0.07, 0.76, fill_color="blue")
    tb_bot = _add_textbox(slide, 0.80, 6.12, 11.82, 0.68, valign=MSO_ANCHOR.MIDDLE)
    _add_md_paragraph(
        tb_bot.text_frame, p["intuition"], first=True, size_pt=13.5,
        body_color="blue", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.28, space_after_pt=0.0,
    )


def _render_pptx_s03(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    assert spec.image_file is not None
    w, h = REQUIRED_ASSETS[spec.image_file]
    _add_picture_exact(slide, ASSETS_DIR / spec.image_file, 0.56, 1.32, w, h)
    p = spec.payload
    _add_reading_column(slide, 8.45, 1.32, 4.32, 5.20, p["panel_title"], p["accent"], p["paragraphs"], size_pt=14.0)


def _render_pptx_s04(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload

    # Table subtitle
    _add_textbox(
        slide, 0.56, 1.04, 12.21, 0.36, p["subtitle"],
        size_pt=12.5, color="slate", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )

    # 2-Row Grouped Header + 4 Data Rows = 6 rows × 8 columns (compact height -> ample breathing room for guide card)
    rows_n = 2 + len(p["rows"])
    cols_n = 8
    tbl_shape = slide.shapes.add_table(rows_n, cols_n, Inches(0.56), Inches(1.44), Inches(12.21), Inches(3.22))
    _no_shadow(tbl_shape)
    tbl = tbl_shape.table
    col_widths = [1.95, 1.51, 1.51, 1.51, 1.51, 1.40, 1.40, 1.42]
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)

    # Merge top header groups
    tbl.cell(0, 0).merge(tbl.cell(1, 0))
    tbl.cell(0, 1).merge(tbl.cell(0, 2))
    tbl.cell(0, 3).merge(tbl.cell(0, 4))
    tbl.cell(0, 5).merge(tbl.cell(0, 7))

    def _style_hdr(cell, text: str, bg_name: str, align: PP_ALIGN = PP_ALIGN.CENTER, sz: float = 11.5) -> None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(bg_name)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.06)
        cell.margin_top = cell.margin_bottom = Inches(0.04)
        _set_cell_borders(cell, "475569", bottom_only=False)
        cp = cell.text_frame.paragraphs[0]
        cp.alignment = align
        cr = cp.add_run()
        cr.text = text
        _set_run_font(cr, FONT_MAIN, sz, "white", bold=True)

    _style_hdr(tbl.cell(0, 0), "模型", "table_head", PP_ALIGN.LEFT, 12.0)
    _style_hdr(tbl.cell(0, 1), "缺少规则 · Clarify（24 题）", "table_head", PP_ALIGN.CENTER, 11.5)
    _style_hdr(tbl.cell(0, 3), "措辞含糊 · Orchid（16 题）", "table_head", PP_ALIGN.CENTER, 11.5)
    _style_hdr(tbl.cell(0, 5), "全量 40 题汇总", "table_head", PP_ALIGN.CENTER, 11.5)

    sub_headers = ["直接写代码", "五阶段 Spec", "直接写代码", "五阶段 Spec", "直接写代码", "五阶段 Spec", "清晰原题对照"]
    for idx, sh_txt in enumerate(sub_headers, start=1):
        _style_hdr(tbl.cell(1, idx), sh_txt, "table_subhead", PP_ALIGN.CENTER, 11.0)

    # Populate 4 model / pooled rows
    for ri, row in enumerate(p["rows"]):
        is_sum = row["is_summary"]
        base_bg = "blue_soft" if is_sum else ("slate_soft" if ri % 2 == 1 else "white")

        c0 = tbl.cell(ri + 2, 0)
        c0.fill.solid()
        c0.fill.fore_color.rgb = rgb(base_bg)
        c0.vertical_anchor = MSO_ANCHOR.MIDDLE
        c0.margin_left = Inches(0.10)
        c0.margin_right = Inches(0.05)
        c0.margin_top = c0.margin_bottom = Inches(0.05)
        _set_cell_borders(c0, "CBD5E1" if is_sum else "E2E8F0", bottom_only=True)
        cp0 = c0.text_frame.paragraphs[0]
        cp0.alignment = PP_ALIGN.LEFT
        cr0 = cp0.add_run()
        cr0.text = row["label"]
        _set_run_font(cr0, FONT_MAIN, 12.0, "ink", bold=True)

        for ci, (task_p, micro_p, tone) in enumerate(row["cells"], start=1):
            cell = tbl.cell(ri + 2, ci)
            cell_bg = base_bg
            fg_top = "ink"
            fg_sub = "slate"
            if tone == "pos_strong":
                cell_bg = "emerald_soft"
                fg_top = "emerald"
                fg_sub = "emerald"
            elif tone == "neg_strong":
                cell_bg = "crimson_soft"
                fg_top = "crimson"
                fg_sub = "crimson"
            elif tone == "pos":
                fg_top = "emerald"
            elif tone == "neg":
                fg_top = "crimson"
            elif tone == "ref":
                fg_top = "blue"

            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(cell_bg)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.04)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            _set_cell_borders(cell, "CBD5E1" if is_sum else "E2E8F0", bottom_only=True)

            p1 = cell.text_frame.paragraphs[0]
            p1.alignment = PP_ALIGN.CENTER
            p1.space_after = Pt(1.5)
            r1 = p1.add_run()
            r1.text = f"{task_p:.1f}%"
            _set_run_font(r1, FONT_MAIN, 13.0, fg_top, bold=True)

            p2 = cell.text_frame.add_paragraph()
            p2.alignment = PP_ALIGN.CENTER
            r2 = p2.add_run()
            r2.text = f"用例 {micro_p:.1f}%"
            _set_run_font(r2, FONT_MAIN, 10.5, fg_sub, bold=is_sum)

    # Bottom Reading Guide Panel (generous 2.00 in height so Windows PowerPoint has ample bottom padding)
    gy, gh = 4.86, 2.00
    _add_rect(slide, 0.56, gy, 12.21, gh, fill_color="white", border_color="border", border_pt=1.0)
    _add_rect(slide, 0.56, gy, 0.07, gh, fill_color="blue")
    _add_textbox(
        slide, 0.80, gy + 0.12, 3.00, 0.32, p["guide_title"],
        size_pt=13.5, color="blue", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    tb_g = _add_textbox(slide, 0.80, gy + 0.48, 11.78, gh - 0.60, valign=MSO_ANCHOR.TOP)
    for idx, gp in enumerate(p["guide_paragraphs"]):
        _add_md_paragraph(
            tb_g.text_frame, gp, first=(idx == 0), size_pt=13.5,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT,
            line_spacing=1.30, space_after_pt=6.0 if idx == 0 else 0.0,
        )


def _render_pptx_takeaway_chart_narrative(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    assert spec.takeaway is not None and spec.image_file is not None
    _add_takeaway_banner(slide, spec.takeaway, spec.takeaway_accent, spec.takeaway_bg, y=1.08, h=0.66, size_pt=14.5)
    w, h = REQUIRED_ASSETS[spec.image_file]
    _add_picture_exact(slide, ASSETS_DIR / spec.image_file, 0.56, 1.88, w, h)
    p = spec.payload
    _add_reading_column(slide, 8.45, 1.88, 4.32, 4.95, p["panel_title"], p["accent"], p["paragraphs"], size_pt=13.6)


def _render_pptx_s09(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    assert spec.takeaway is not None
    _add_takeaway_banner(slide, spec.takeaway, spec.takeaway_accent, spec.takeaway_bg, y=1.08, h=0.66, size_pt=14.5)
    p = spec.payload

    for col_x, col_key in ((0.56, "left"), (6.85, "right")):
        c = p[col_key]
        col_w, col_y, col_h = 5.92, 1.90, 4.94
        _add_rect(slide, col_x, col_y, col_w, col_h, fill_color="white", border_color="border", border_pt=1.0)
        _add_rect(slide, col_x, col_y, 0.07, col_h, fill_color=c["accent"])

        _add_textbox(
            slide, col_x + 0.24, col_y + 0.14, col_w - 0.44, 0.40, c["title"],
            size_pt=17.0, color=c["accent"], bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
        )
        tb_l = _add_textbox(slide, col_x + 0.24, col_y + 0.60, col_w - 0.44, 0.96, valign=MSO_ANCHOR.MIDDLE)
        _add_md_paragraph(
            tb_l.text_frame, c["lead"], first=True, size_pt=13.6,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.30, space_after_pt=0.0,
        )

        _add_rect(slide, col_x + 0.24, col_y + 1.66, col_w - 0.44, 1.38, fill_color="code_bg", border_color="border_strong", border_pt=0.75)
        _add_textbox(
            slide, col_x + 0.36, col_y + 1.72, col_w - 0.68, 1.26, c["code"],
            font_name=FONT_CODE, size_pt=13.5, color="ink", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.26,
        )

        _add_rect(slide, col_x + 0.24, col_y + 3.18, col_w - 0.44, 1.58, fill_color=c["note_bg"], border_color="border", border_pt=0.75)
        tb_n = _add_textbox(slide, col_x + 0.38, col_y + 3.24, col_w - 0.72, 1.46, valign=MSO_ANCHOR.MIDDLE)
        _add_md_paragraph(
            tb_n.text_frame, c["note_body"], first=True, size_pt=13.4,
            body_color="body", bold_color="ink",
            prefix=(c["note_title"], True, c["accent"]),
            align=PP_ALIGN.LEFT, line_spacing=1.30, space_after_pt=0.0,
        )


def _render_pptx_s10(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload

    # 1. Top Core Conclusion Banner
    _add_takeaway_banner(slide, p["core_conclusion"], "blue", "blue_soft", y=1.06, h=0.72, size_pt=14.5)

    # 2. Middle Block: 3 Expanded Discovery Rows
    box_y, box_h = 1.90, 2.86
    row_h = box_h / 3.0
    _add_rect(slide, 0.56, box_y, 12.21, box_h, fill_color="white", border_color="border", border_pt=1.0)

    for idx, d in enumerate(p["discoveries"]):
        ry = box_y + idx * row_h
        if idx > 0:
            _add_rect(slide, 0.78, ry, 11.77, 0.014, fill_color="border")

        pill = _add_rect(
            slide, 0.78, ry + (row_h - 0.42) / 2.0, 2.04, 0.42,
            fill_color=d["badge_bg"], rounded=True, radius=0.35,
        )
        ptf = pill.text_frame
        ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
        ptf.margin_left = ptf.margin_right = Inches(0.05)
        ptf.margin_top = ptf.margin_bottom = 0
        pp = ptf.paragraphs[0]
        pp.alignment = PP_ALIGN.CENTER
        pr = pp.add_run()
        pr.text = d["badge"]
        _set_run_font(pr, FONT_MAIN, 13.0, d["badge_fg"], bold=True)

        tb_d = _add_textbox(slide, 3.00, ry + 0.06, 9.56, row_h - 0.12, valign=MSO_ANCHOR.MIDDLE)
        _add_md_paragraph(
            tb_d.text_frame, d["text"], first=True, size_pt=13.5,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.28, space_after_pt=0.0,
        )

    # 3. Bottom Two Clean Columns (Generous 1.96 in height!)
    bot_y, bot_h = 4.90, 1.96
    for cx, ctitle, caccent, clines in (
        (0.56, "实践启示", "emerald", p["implications"]),
        (6.85, "研究边界", "slate", p["boundaries"]),
    ):
        _add_rect(slide, cx, bot_y, 5.92, bot_h, fill_color="white", border_color="border", border_pt=1.0)
        _add_rect(slide, cx, bot_y, 0.07, bot_h, fill_color=caccent)
        _add_textbox(
            slide, cx + 0.24, bot_y + 0.12, 5.44, 0.34, ctitle,
            size_pt=14.5, color=caccent if caccent != "slate" else "body", bold=True,
            align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
        )
        tb = _add_textbox(slide, cx + 0.24, bot_y + 0.50, 5.44, 1.34, valign=MSO_ANCHOR.TOP)
        for i, ln in enumerate(clines):
            _add_md_paragraph(
                tb.text_frame, ln, first=(i == 0), size_pt=13.2,
                body_color="body", bold_color="ink",
                prefix=("•  ", True, caccent),
                align=PP_ALIGN.LEFT, line_spacing=1.28, space_after_pt=6.0 if i == 0 else 0.0,
            )


def _render_pptx_s11(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload

    # Strictly Judge-Facing Team Division Table
    rows_n = 1 + len(p["rows"])
    cols_n = len(p["headers"])
    tbl_shape = slide.shapes.add_table(rows_n, cols_n, Inches(0.56), Inches(1.22), Inches(12.21), Inches(3.26))
    _no_shadow(tbl_shape)
    tbl = tbl_shape.table
    col_widths = [1.92, 2.38, 6.86, 1.05]
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)

    for ci, htext in enumerate(p["headers"]):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb("table_head")
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.12)
        cell.margin_top = cell.margin_bottom = Inches(0.08)
        _set_cell_borders(cell, "1E293B", bottom_only=True)
        cp = cell.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER if ci == 3 else PP_ALIGN.LEFT
        cr = cp.add_run()
        cr.text = htext
        _set_run_font(cr, FONT_MAIN, 13.0, "white", bold=True)

    for ri, row in enumerate(p["rows"]):
        bg_name = "slate_soft" if ri % 2 == 1 else "white"
        for ci, val in enumerate(row):
            cell = tbl.cell(ri + 1, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(bg_name)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.08)
            _set_cell_borders(cell, "E2E8F0", bottom_only=True)
            if ci == 2:
                _add_md_paragraph(
                    cell.text_frame, val, first=True, size_pt=13.0,
                    body_color="body", bold_color="ink", align=PP_ALIGN.LEFT, line_spacing=1.30, space_after_pt=0.0,
                )
            else:
                cp = cell.text_frame.paragraphs[0]
                cp.alignment = PP_ALIGN.CENTER if ci == 3 else PP_ALIGN.LEFT
                cr = cp.add_run()
                cr.text = val
                fg = "emerald" if ci == 3 else ("ink" if ci == 0 else "body")
                _set_run_font(cr, FONT_MAIN, 13.5 if ci in (0, 3) else 13.0, fg, bold=(ci in (0, 3)))

    # Dignified Academic Thank-You Bookend Panel (echoes S01 Cover)
    ty, th = 4.84, 1.92
    _add_rect(slide, 0.56, ty, 12.21, th, fill_color="cover")
    _add_rect(slide, 0.56, ty, 0.09, th, fill_color="emerald_bright")
    _add_textbox(
        slide, 1.06, ty + 0.30, 11.20, 0.58, p["thanks_title"],
        size_pt=26.0, color="white", bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 1.06, ty + 0.96, 7.60, 0.42, p["thanks_sub"],
        size_pt=16.0, color="cover_sub", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE,
    )
    _add_textbox(
        slide, 8.60, ty + 1.00, 3.80, 0.38, p["thanks_team"],
        size_pt=13.5, color="cover_muted", align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE,
    )


def _render_pptx_b1(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload
    assert spec.image_file is not None

    # Left: Compact statistical table (w=6.00)
    rows_n = 1 + len(p["rows"])
    cols_n = len(p["headers"])
    tbl_shape = slide.shapes.add_table(rows_n, cols_n, Inches(0.56), Inches(1.18), Inches(6.00), Inches(3.22))
    _no_shadow(tbl_shape)
    tbl = tbl_shape.table
    col_widths = [1.58, 1.12, 1.12, 1.46, 0.72]
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)

    for ci, htext in enumerate(p["headers"]):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb("table_head")
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.04)
        cell.margin_top = cell.margin_bottom = Inches(0.04)
        _set_cell_borders(cell, "1E293B", bottom_only=True)
        cp = cell.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = htext
        _set_run_font(cr, FONT_MAIN, 10.5, "white", bold=True)

    for ri, row in enumerate(p["rows"]):
        is_sum = ri >= 3
        bg_name = "blue_soft" if ri == 5 else ("slate_soft" if ri % 2 == 1 else "white")
        for ci, val in enumerate(row):
            cell = tbl.cell(ri + 1, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(bg_name)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.04)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            _set_cell_borders(cell, "E2E8F0", bottom_only=True)
            cp = cell.text_frame.paragraphs[0]
            cp.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            cr = cp.add_run()
            cr.text = val
            fg = "ink"
            if ci == 3:
                fg = "emerald" if val.startswith("+") else ("crimson" if val.startswith("-") else "ink")
            _set_run_font(cr, FONT_MAIN, 10.5, fg, bold=(is_sum or ci == 0))

    # Left bottom CI & set-intersection card
    _add_rect(slide, 0.56, 4.58, 6.00, 2.26, fill_color="white", border_color="border", border_pt=1.0)
    _add_rect(slide, 0.56, 4.58, 0.06, 2.26, fill_color="blue")
    tb_ci = _add_textbox(slide, 0.76, 4.66, 5.66, 2.10, valign=MSO_ANCHOR.MIDDLE)
    for idx, ln in enumerate(p["ci_lines"]):
        _add_md_paragraph(
            tb_ci.text_frame, ln, first=(idx == 0), size_pt=11.0,
            body_color="body", bold_color="ink",
            prefix=("•  ", True, "emerald" if idx == 3 else "blue"),
            align=PP_ALIGN.LEFT, line_spacing=1.28, space_after_pt=6.0 if idx < 3 else 0.0,
        )

    # Right 1:1 chart (6.0 x 4.95 in)
    w, h = REQUIRED_ASSETS[spec.image_file]
    _add_picture_exact(slide, ASSETS_DIR / spec.image_file, 6.76, 1.24, w, h)
    _add_textbox(
        slide, 6.76, 6.32, 6.00, 0.34, p["img_caption"],
        size_pt=10.8, color="muted", align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )


def _render_pptx_b2(slide, spec: SlideSpec) -> None:
    _add_header_footer(slide, spec)
    p = spec.payload
    assert spec.image_file is not None

    # Left 1:1 chart (6.2 x 4.95 in)
    w, h = REQUIRED_ASSETS[spec.image_file]
    _add_picture_exact(slide, ASSETS_DIR / spec.image_file, 0.56, 1.24, w, h)
    _add_textbox(
        slide, 0.56, 6.32, 6.20, 0.34, p["img_caption"],
        size_pt=10.8, color="muted", align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Right 4 complete-sentence judge-facing blocks
    cx, cw, cy, ch = 6.96, 5.81, 1.18, 5.66
    _add_rect(slide, cx, cy, cw, ch, fill_color="white", border_color="border", border_pt=1.0)
    _add_rect(slide, cx, cy, 0.06, ch, fill_color="slate")
    tb = _add_textbox(slide, cx + 0.24, cy + 0.18, cw - 0.42, ch - 0.36, valign=MSO_ANCHOR.MIDDLE)
    for idx, item_md in enumerate(p["items"]):
        _add_md_paragraph(
            tb.text_frame, item_md, first=(idx == 0), size_pt=12.6,
            body_color="body", bold_color="ink", align=PP_ALIGN.LEFT,
            line_spacing=1.32, space_after_pt=11.0 if idx < len(p["items"]) - 1 else 0.0,
        )


def generate_pptx(slides: list[SlideSpec], out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank_layout = prs.slide_layouts[6]

    dispatch = {
        "cover": _render_pptx_cover,
        "s02_example": _render_pptx_s02,
        "chart_narrative_s03": _render_pptx_s03,
        "s04_overview_table": _render_pptx_s04,
        "takeaway_chart_narrative": _render_pptx_takeaway_chart_narrative,
        "s09_mechanisms": _render_pptx_s09,
        "s10_summary": _render_pptx_s10,
        "s11_team_thanks": _render_pptx_s11,
        "b1_stats": _render_pptx_b1,
        "b2_methods": _render_pptx_b2,
    }

    for spec in slides:
        slide = prs.slides.add_slide(blank_layout)
        dispatch[spec.kind](slide, spec)
        # Apply CJK kinsoku line-breaking globally to EVERY paragraph (shapes + tables)
        for sh in slide.shapes:
            if sh.has_text_frame:
                for par in sh.text_frame.paragraphs:
                    _set_p_kinsoku(par)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for par in cell.text_frame.paragraphs:
                            _set_p_kinsoku(par)
        slide.notes_slide.notes_text_frame.text = spec.notes

    prs.save(str(out_path))
    print(f"[OK] Generated {out_path} ({len(slides)} slides)")


# ---------------------------------------------------------------------------
# HTML Generator (1280 x 720 px, Exact 1:1 Parity with PPTX, Print-Ready)
# ---------------------------------------------------------------------------
def _e(text: str) -> str:
    return html_lib.escape(text)


def _html_header(spec: SlideSpec) -> str:
    return (
        f'<div class="s-head">'
        f'<h2 style="font-size:{_title_pt(spec.title)}pt">{_e(spec.title)}</h2>'
        f'<span class="s-tag">{_e(spec.tag)}</span>'
        f'</div>'
    )


def _html_footer(spec: SlideSpec) -> str:
    return (
        f'<div class="s-foot">'
        f'<span>Spec or Vibe? · 跨模型受控实验汇报</span>'
        f'<span>{_e(spec.page_label)}</span>'
        f'</div>'
    )


def _html_takeaway(md_text: str, accent: str, bg: str, size_pt: float = 14.5) -> str:
    bc = accent if accent != "slate" else "ink"
    return (
        f'<div class="takeaway" style="background:{hex_color(bg)};border-left-color:{hex_color(accent)};font-size:{size_pt}pt">'
        f'<p>{md_to_html(md_text, bold_color=bc)}</p>'
        f'</div>'
    )


def _html_reading_col(title: str, accent: str, paragraphs: list[str], extra_cls: str = "") -> str:
    tc = hex_color(accent if accent != "slate" else "body")
    ps = "".join(f'<p>{md_to_html(pa, bold_color="ink")}</p>' for pa in paragraphs)
    return f"""
    <div class="read-col {extra_cls}" style="border-left-color:{hex_color(accent)}">
      <div class="read-title" style="color:{tc}">{_e(title)}</div>
      <div class="read-body">{ps}</div>
    </div>
    """


def _render_html_slide_inner(spec: SlideSpec) -> tuple[str, str]:
    if spec.kind == "cover":
        p = spec.payload
        inner = f"""
        <div class="cover-wrap">
          <div class="cover-rule"></div>
          <div class="cover-content">
            <div class="cover-eyebrow">{_e(p['eyebrow'])}</div>
            <h1 class="cover-title">{_e(spec.title)}</h1>
            <div class="cover-sub">{_e(p['subtitle'])}</div>
            <div class="cover-div"></div>
            <div class="cover-meta">{_e(p['subline'])}</div>
            <div class="cover-team">汇报成员：{_e(p['team'])}</div>
          </div>
        </div>
        <div class="cover-page">{_e(spec.page_label)}</div>
        """
        return "cover", inner

    if spec.kind == "s02_example":
        p = spec.payload
        cols = []
        for k in ("left", "right"):
            c = p[k]
            ac = hex_color(c["accent"])
            bbg = hex_color(c["badge_bg"])
            cols.append(f"""
            <div class="panel panel-s02" style="border-left-color:{ac}">
              <div class="panel-head">
                <h3 style="color:{ac}">{_e(c['title'])}</h3>
                <span class="score-badge" style="background:{bbg};color:{ac}">{_e(c['badge'])}</span>
              </div>
              <p class="s02-lead">{md_to_html(c['lead'], bold_color='ink')}</p>
              <pre class="code-box code-s02">{_e(c['code'])}</pre>
              <p class="s02-con">{md_to_html(c['consequence'], bold_color=c['accent'])}</p>
            </div>
            """)
        body = f"""
        <div class="strip" style="background:{hex_color('slate_soft')};border-left-color:{hex_color('slate')}">
          <p>{md_to_html(p['problem'], bold_color='ink')}</p>
        </div>
        <div class="two-col s02-cols">{''.join(cols)}</div>
        <div class="strip strip-bot" style="background:{hex_color('blue_soft')};border-left-color:{hex_color('blue')};color:{hex_color('blue')}">
          <p>{md_to_html(p['intuition'], bold_color='ink')}</p>
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "chart_narrative_s03":
        assert spec.image_file is not None
        p = spec.payload
        body = f"""
        <div class="asym-s03">
          <div class="asym-chart-s03">
            <img src="./assets/{_e(spec.image_file)}" alt="{_e(spec.title)}" class="img-s03" />
          </div>
          {_html_reading_col(p['panel_title'], p['accent'], p['paragraphs'], 'read-s03')}
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "s04_overview_table":
        p = spec.payload
        trs = []
        for ri, row in enumerate(p["rows"]):
            is_sum = row["is_summary"]
            rcls = "s04-sum" if is_sum else ("s04-alt" if ri % 2 == 1 else "")
            tds = [f'<td class="s04-model">{_e(row["label"])}</td>']
            for task_p, micro_p, tone in row["cells"]:
                bg_style = ""
                top_clr = hex_color("ink")
                sub_clr = hex_color("slate")
                if tone == "pos_strong":
                    bg_style = f"background:{hex_color('emerald_soft')};"
                    top_clr = sub_clr = hex_color("emerald")
                elif tone == "neg_strong":
                    bg_style = f"background:{hex_color('crimson_soft')};"
                    top_clr = sub_clr = hex_color("crimson")
                elif tone == "pos":
                    top_clr = hex_color("emerald")
                elif tone == "neg":
                    top_clr = hex_color("crimson")
                elif tone == "ref":
                    top_clr = hex_color("blue")
                sub_fw = "700" if is_sum else "400"
                tds.append(
                    f'<td style="{bg_style}">'
                    f'<div class="cell-top" style="color:{top_clr}">{task_p:.1f}%</div>'
                    f'<div class="cell-sub" style="color:{sub_clr};font-weight:{sub_fw}">用例 {micro_p:.1f}%</div>'
                    f'</td>'
                )
            trs.append(f'<tr class="{rcls}">{"".join(tds)}</tr>')

        gps = "".join(f'<p>{md_to_html(g, bold_color="ink")}</p>' for g in p["guide_paragraphs"])
        body = f"""
        <div class="s04-sub">{_e(p['subtitle'])}</div>
        <table class="s04-tbl">
          <thead>
            <tr>
              <th rowspan="2" class="th-left" style="width:188px">模型</th>
              <th colspan="2">缺少规则 · Clarify（24 题）</th>
              <th colspan="2">措辞含糊 · Orchid（16 题）</th>
              <th colspan="3">全量 40 题汇总</th>
            </tr>
            <tr class="th-sub">
              <th>直接写代码</th><th>五阶段 Spec</th>
              <th>直接写代码</th><th>五阶段 Spec</th>
              <th>直接写代码</th><th>五阶段 Spec</th><th>清晰原题对照</th>
            </tr>
          </thead>
          <tbody>{''.join(trs)}</tbody>
        </table>
        <div class="s04-guide">
          <div class="s04-guide-title">{_e(p['guide_title'])}</div>
          <div class="s04-guide-body">{gps}</div>
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "takeaway_chart_narrative":
        assert spec.takeaway is not None and spec.image_file is not None
        p = spec.payload
        body = (
            _html_takeaway(spec.takeaway, spec.takeaway_accent, spec.takeaway_bg, size_pt=14.5)
            + f"""
            <div class="asym-main">
              <div class="asym-chart-main">
                <img src="./assets/{_e(spec.image_file)}" alt="{_e(spec.title)}" class="img-main" />
              </div>
              {_html_reading_col(p['panel_title'], p['accent'], p['paragraphs'], 'read-main')}
            </div>
            """
        )
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "s09_mechanisms":
        assert spec.takeaway is not None
        p = spec.payload
        cols = []
        for k in ("left", "right"):
            c = p[k]
            ac = hex_color(c["accent"])
            nbg = hex_color(c["note_bg"])
            cols.append(f"""
            <div class="panel panel-s09" style="border-left-color:{ac}">
              <h3 class="s09-h3" style="color:{ac}">{_e(c['title'])}</h3>
              <p class="s09-lead">{md_to_html(c['lead'], bold_color='ink')}</p>
              <pre class="code-box code-s09">{_e(c['code'])}</pre>
              <div class="s09-note" style="background:{nbg}">
                <p><strong style="color:{ac}">{_e(c['note_title'])}</strong>{md_to_html(c['note_body'], bold_color='ink')}</p>
              </div>
            </div>
            """)
        body = (
            _html_takeaway(spec.takeaway, spec.takeaway_accent, spec.takeaway_bg, size_pt=14.5)
            + f'<div class="two-col s09-cols">{"".join(cols)}</div>'
        )
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "s10_summary":
        p = spec.payload
        rows = []
        for d in p["discoveries"]:
            rows.append(f"""
            <div class="disc-row">
              <span class="disc-badge" style="background:{hex_color(d['badge_bg'])};color:{hex_color(d['badge_fg'])}">{_e(d['badge'])}</span>
              <p class="disc-text">{md_to_html(d['text'], bold_color='ink')}</p>
            </div>
            """)
        imp_lis = "".join(
            f'<li><span class="dot" style="color:{hex_color("emerald")}">•</span><span>{md_to_html(x, bold_color="ink")}</span></li>'
            for x in p["implications"]
        )
        bnd_lis = "".join(
            f'<li><span class="dot" style="color:{hex_color("slate")}">•</span><span>{md_to_html(x, bold_color="ink")}</span></li>'
            for x in p["boundaries"]
        )
        body = (
            _html_takeaway(p["core_conclusion"], "blue", "blue_soft", size_pt=14.5)
            + f'<div class="disc-box">{"".join(rows)}</div>'
            + f"""
            <div class="two-col s10-bot">
              <div class="panel panel-bot" style="border-left-color:{hex_color('emerald')}">
                <h3 class="bot-h3" style="color:{hex_color('emerald')}">实践启示</h3>
                <ul class="clean-list bot-list">{imp_lis}</ul>
              </div>
              <div class="panel panel-bot" style="border-left-color:{hex_color('slate')}">
                <h3 class="bot-h3" style="color:{hex_color('body')}">研究边界</h3>
                <ul class="clean-list bot-list">{bnd_lis}</ul>
              </div>
            </div>
            """
        )
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "s11_team_thanks":
        p = spec.payload
        ths = "".join(
            f'<th style="text-align:{"center" if i == 3 else "left"}">{_e(h)}</th>'
            for i, h in enumerate(p["headers"])
        )
        trs = []
        for ri, row in enumerate(p["rows"]):
            rcls = "s11-alt" if ri % 2 == 1 else ""
            tds = [
                f'<td class="s11-name">{_e(row[0])}</td>',
                f'<td class="s11-role">{_e(row[1])}</td>',
                f'<td class="s11-desc">{md_to_html(row[2], bold_color="ink")}</td>',
                f'<td class="s11-pct">{_e(row[3])}</td>',
            ]
            trs.append(f'<tr class="{rcls}">{"".join(tds)}</tr>')
        body = f"""
        <table class="data-tbl s11-tbl">
          <thead><tr>{ths}</tr></thead>
          <tbody>{''.join(trs)}</tbody>
        </table>
        <div class="thanks-card">
          <div class="thanks-rule"></div>
          <div class="thanks-inner">
            <div class="thanks-title">{_e(p['thanks_title'])}</div>
            <div class="thanks-bottom">
              <span class="thanks-sub">{_e(p['thanks_sub'])}</span>
              <span class="thanks-team">{_e(p['thanks_team'])}</span>
            </div>
          </div>
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "b1_stats":
        p = spec.payload
        assert spec.image_file is not None
        ths = "".join(
            f'<th style="text-align:{"left" if i == 0 else "center"}">{_e(h)}</th>'
            for i, h in enumerate(p["headers"])
        )
        trs = []
        for ri, row in enumerate(p["rows"]):
            rcls = "row-total" if ri == 5 else ("row-sum" if ri >= 3 else "")
            tds = []
            for ci, val in enumerate(row):
                align = "left" if ci == 0 else "center"
                st_str = ""
                if ci == 3:
                    if val.startswith("+"):
                        st_str = f"color:{hex_color('emerald')};font-weight:700"
                    elif val.startswith("-"):
                        st_str = f"color:{hex_color('crimson')};font-weight:700"
                elif ci == 0 or ri >= 3:
                    st_str = "font-weight:700"
                tds.append(f'<td style="text-align:{align};{st_str}">{_e(val)}</td>')
            trs.append(f'<tr class="{rcls}">{"".join(tds)}</tr>')
        ci_lis = "".join(
            f'<li><span class="dot" style="color:{hex_color("emerald" if idx == 3 else "blue")}">•</span><span>{md_to_html(ln, bold_color="ink")}</span></li>'
            for idx, ln in enumerate(p["ci_lines"])
        )
        body = f"""
        <div class="b1-grid">
          <div class="b1-left">
            <table class="data-tbl b1-tbl">
              <thead><tr>{ths}</tr></thead>
              <tbody>{''.join(trs)}</tbody>
            </table>
            <div class="ci-panel">
              <ul class="clean-list ci-list">{ci_lis}</ul>
            </div>
          </div>
          <div class="b1-right">
            <img src="./assets/{_e(spec.image_file)}" alt="{_e(spec.title)}" class="img-b1" />
            <div class="img-cap">{_e(p['img_caption'])}</div>
          </div>
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    if spec.kind == "b2_methods":
        p = spec.payload
        assert spec.image_file is not None
        items_html = "".join(
            f'<p class="b2-item">{md_to_html(item_md, bold_color="ink")}</p>'
            for item_md in p["items"]
        )
        body = f"""
        <div class="b2-grid">
          <div class="b2-left">
            <img src="./assets/{_e(spec.image_file)}" alt="{_e(spec.title)}" class="img-b2" />
            <div class="img-cap">{_e(p['img_caption'])}</div>
          </div>
          <div class="b2-right">{items_html}</div>
        </div>
        """
        return "", _html_header(spec) + f'<div class="s-body">{body}</div>' + _html_footer(spec)

    raise ValueError(f"Unknown slide kind: {spec.kind}")


def generate_html(slides: list[SlideSpec], out_path: Path) -> None:
    units: list[str] = []
    for idx, spec in enumerate(slides):
        extra_cls, inner = _render_html_slide_inner(spec)
        cls_attr = f"slide {extra_cls}".strip()
        units.append(f"""
        <div class="slide-unit" data-index="{idx}" data-id="{_e(spec.slide_id)}">
          <section class="{cls_attr}">{inner}</section>
          <aside class="speaker-note" aria-label="演讲者备注">
            <div class="note-label">{_e(spec.slide_id)} · {_e(spec.script_heading)}</div>
            <p>{_e(spec.notes)}</p>
          </aside>
        </div>
        """)

    doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Spec or Vibe? · 跨模型受控实验汇报</title>
<style>
@page {{ size: 1280px 720px; margin: 0; }}
:root {{
  --ivory: {hex_color('ivory')};
  --cover: {hex_color('cover')};
  --white: {hex_color('white')};
  --ink: {hex_color('ink')};
  --body: {hex_color('body')};
  --slate: {hex_color('slate')};
  --muted: {hex_color('muted')};
  --border: {hex_color('border')};
  --border-strong: {hex_color('border_strong')};
  --pill-bg: {hex_color('pill_bg')};
  --pill-text: {hex_color('pill_text')};
  --code-bg: {hex_color('code_bg')};
  --table-head: {hex_color('table_head')};
  --table-subhead: {hex_color('table_subhead')};
  --sans: {CSS_FONT_MAIN};
  --mono: {CSS_FONT_CODE};
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  font-family: var(--sans);
  color: var(--ink);
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
body {{
  background: #1E293B;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
  padding: 24px 0 88px;
}}
.slide-unit {{ display: flex; flex-direction: column; align-items: center; gap: 10px; }}
.slide {{
  width: 1280px;
  height: 720px;
  background: var(--ivory);
  position: relative;
  overflow: hidden;
  padding: 20px 54px 16px;
  display: flex;
  flex-direction: column;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.32);
  page-break-after: always;
  break-after: page;
}}

/* Cover Slide */
.slide.cover {{ background: var(--cover); color: #FFFFFF; padding: 0; justify-content: center; }}
.cover-wrap {{ display: flex; align-items: stretch; margin-left: 92px; margin-right: 72px; }}
.cover-rule {{ width: 6px; background: {hex_color('emerald_bright')}; flex-shrink: 0; margin-right: 32px; }}
.cover-content {{ display: flex; flex-direction: column; justify-content: center; padding: 6px 0; }}
.cover-eyebrow {{ font-size: 15pt; font-weight: 700; color: {hex_color('emerald_bright')}; letter-spacing: 0.06em; margin-bottom: 14px; }}
.cover-title {{ font-size: 54pt; font-weight: 700; line-height: 1.08; color: #FFFFFF; margin-bottom: 20px; }}
.cover-sub {{ font-size: 26pt; font-weight: 700; color: {hex_color('cover_sub')}; line-height: 1.25; margin-bottom: 28px; }}
.cover-div {{ width: 230px; height: 2px; background: var(--slate); margin-bottom: 22px; }}
.cover-meta {{ font-size: 17pt; color: {hex_color('cover_muted')}; margin-bottom: 34px; }}
.cover-team {{ font-size: 18.5pt; font-weight: 700; color: #FFFFFF; }}
.cover-page {{ position: absolute; right: 54px; bottom: 22px; font-size: 10.5pt; color: var(--muted); }}

/* Header & Footer */
.s-head {{
  height: 68px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1.5px solid var(--border);
  padding-bottom: 8px;
  flex-shrink: 0;
}}
.s-head h2 {{ font-weight: 700; color: var(--ink); line-height: 1.15; white-space: nowrap; }}
.s-tag {{
  background: var(--pill-bg);
  color: var(--pill-text);
  font-size: 11pt;
  font-weight: 700;
  padding: 6px 15px;
  border-radius: 999px;
  white-space: nowrap;
  flex-shrink: 0;
}}
.s-body {{
  flex: 1;
  display: flex;
  flex-direction: column;
  padding-top: 12px;
  padding-bottom: 8px;
  min-height: 0;
}}
.s-foot {{
  height: 36px;
  border-top: 1.2px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 10.5pt;
  color: var(--muted);
  flex-shrink: 0;
}}

/* Prominent 1-Sentence Takeaway Banner */
.takeaway {{
  min-height: 62px;
  border: 1px solid var(--border);
  border-left: 6px solid {hex_color('blue')};
  padding: 8px 20px;
  display: flex;
  align-items: center;
  color: var(--ink);
  line-height: 1.26;
  white-space: pre-line;
  flex-shrink: 0;
}}
.takeaway strong {{ font-weight: 700; }}

/* Asymmetric 2-Column Reading Layout (S03, S05-S08) */
.asym-s03 {{
  flex: 1;
  display: grid;
  grid-template-columns: 739px 415px;
  gap: 18px;
  align-items: center;
}}
.img-s03 {{ width: 739px; height: 499px; object-fit: contain; display: block; }}
.asym-main {{
  margin-top: 12px;
  flex: 1;
  display: grid;
  grid-template-columns: 739px 415px;
  gap: 18px;
  align-items: stretch;
}}
.asym-chart-main {{ display: flex; align-items: center; justify-content: center; }}
.img-main {{ width: 739px; height: 475px; object-fit: contain; display: block; }}

.read-col {{
  background: var(--white);
  border: 1px solid var(--border);
  border-left: 5px solid var(--slate);
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
}}
.read-s03 {{ height: 499px; }}
.read-main {{ height: 475px; }}
.read-title {{
  font-size: 13.5pt;
  font-weight: 700;
  padding-bottom: 10px;
  margin-bottom: 14px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}}
.read-body {{
  display: flex;
  flex-direction: column;
  gap: 14px;
  font-size: 13.6pt;
  line-height: 1.40;
  color: var(--body);
}}
.read-s03 .read-body {{ font-size: 14pt; }}
.read-body strong {{ color: var(--ink); font-weight: 700; }}

/* S02 Example */
.strip {{
  min-height: 70px;
  border: 1px solid var(--border);
  border-left: 6px solid var(--slate);
  padding: 10px 20px;
  font-size: 14.5pt;
  line-height: 1.30;
  color: var(--body);
  display: flex;
  align-items: center;
  flex-shrink: 0;
}}
.strip-bot {{ margin-top: 16px; min-height: 68px; font-size: 13.4pt; }}
.two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 36px; }}
.s02-cols {{ margin-top: 16px; flex: 1; min-height: 0; }}
.panel {{
  background: var(--white);
  border: 1px solid var(--border);
  border-left: 6px solid var(--slate);
  padding: 15px 22px;
  display: flex;
  flex-direction: column;
}}
.panel-s02 {{ justify-content: space-between; }}
.panel-head {{ display: flex; justify-content: space-between; align-items: center; }}
.panel-head h3 {{ font-size: 18pt; font-weight: 700; }}
.score-badge {{ font-size: 12pt; font-weight: 700; padding: 5px 14px; border-radius: 999px; white-space: nowrap; }}
.s02-lead, .s02-con {{ font-size: 14.5pt; line-height: 1.32; color: var(--body); }}
.code-box {{
  font-family: var(--mono);
  font-size: 14.2pt;
  line-height: 1.30;
  color: var(--ink);
  background: var(--code-bg);
  border: 1px solid var(--border-strong);
  padding: 12px 16px;
  white-space: pre;
  overflow: hidden;
}}
.code-s02 {{ height: 92px; display: flex; align-items: center; }}

/* S04 Overview Table */
.s04-sub {{ font-size: 12.5pt; color: var(--slate); margin-bottom: 8px; flex-shrink: 0; }}
.s04-tbl {{
  width: 100%;
  border-collapse: collapse;
  background: var(--white);
  border: 1px solid var(--border-strong);
  table-layout: fixed;
}}
.s04-tbl th {{
  background: var(--table-head);
  color: #FFFFFF;
  font-size: 11.5pt;
  font-weight: 700;
  padding: 7px 6px;
  border: 1px solid #475569;
  text-align: center;
}}
.s04-tbl th.th-left {{ text-align: left; padding-left: 12px; font-size: 12pt; }}
.s04-tbl tr.th-sub th {{ background: var(--table-subhead); font-size: 11pt; padding: 6px 4px; }}
.s04-tbl td {{
  padding: 8px 6px;
  border-bottom: 1px solid var(--border);
  text-align: center;
  vertical-align: middle;
}}
.s04-tbl td.s04-model {{ text-align: left; padding-left: 12px; font-size: 12pt; font-weight: 700; color: var(--ink); }}
.s04-tbl tr.s04-alt {{ background: {hex_color('slate_soft')}; }}
.s04-tbl tr.s04-sum {{ background: {hex_color('blue_soft')}; border-top: 1.5px solid var(--border-strong); }}
.cell-top {{ font-size: 13pt; font-weight: 700; line-height: 1.18; }}
.cell-sub {{ font-size: 10.5pt; margin-top: 2px; line-height: 1.15; }}

.s04-guide {{
  margin-top: 16px;
  flex: 1;
  background: var(--white);
  border: 1px solid var(--border);
  border-left: 6px solid {hex_color('blue')};
  padding: 12px 22px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}}
.s04-guide-title {{ font-size: 13.5pt; font-weight: 700; color: {hex_color('blue')}; margin-bottom: 8px; }}
.s04-guide-body {{ display: flex; flex-direction: column; gap: 8px; font-size: 13.8pt; line-height: 1.36; color: var(--body); }}
.s04-guide-body strong {{ color: var(--ink); }}

/* S09 Mechanisms */
.s09-cols {{ margin-top: 14px; flex: 1; min-height: 0; }}
.panel-s09 {{ padding: 14px 22px; justify-content: space-between; }}
.s09-h3 {{ font-size: 17pt; font-weight: 700; }}
.s09-lead {{ font-size: 13.6pt; color: var(--body); line-height: 1.32; }}
.code-s09 {{ font-size: 13.5pt; height: 132px; display: flex; align-items: center; }}
.s09-note {{
  border: 1px solid var(--border);
  padding: 12px 16px;
  font-size: 13.4pt;
  line-height: 1.32;
  color: var(--body);
  min-height: 148px;
  display: flex;
  align-items: center;
}}

/* S10 Summary */
.disc-box {{
  margin-top: 12px;
  background: var(--white);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
}}
.disc-row {{
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 11px 20px;
  min-height: 88px;
  border-bottom: 1px solid var(--border);
}}
.disc-row:last-child {{ border-bottom: none; }}
.disc-badge {{
  width: 196px;
  text-align: center;
  font-size: 13pt;
  font-weight: 700;
  padding: 7px 10px;
  border-radius: 10px;
  flex-shrink: 0;
}}
.disc-text {{ font-size: 13.5pt; line-height: 1.30; color: var(--body); }}
.s10-bot {{ margin-top: 14px; flex: 1; }}
.panel-bot {{ padding: 12px 20px; }}
.bot-h3 {{ font-size: 14.5pt; font-weight: 700; margin-bottom: 8px; }}
.clean-list {{ list-style: none; display: flex; flex-direction: column; gap: 8px; }}
.clean-list li {{ display: flex; gap: 9px; align-items: flex-start; }}
.clean-list .dot {{ font-weight: 700; flex-shrink: 0; }}
.bot-list {{ font-size: 13.2pt; line-height: 1.30; color: var(--body); gap: 7px; }}

/* S11 Team & Thanks */
.data-tbl {{
  width: 100%;
  border-collapse: collapse;
  background: var(--white);
  border: 1px solid var(--border);
}}
.data-tbl th {{ background: var(--table-head); color: #FFFFFF; font-weight: 700; padding: 10px 12px; }}
.data-tbl td {{ padding: 12px 12px; border-bottom: 1px solid var(--border); line-height: 1.34; vertical-align: middle; }}
.s11-tbl {{ font-size: 13pt; }}
.s11-tbl tr.s11-alt {{ background: {hex_color('slate_soft')}; }}
.s11-name {{ width: 184px; white-space: nowrap; font-weight: 700; font-size: 13.5pt; color: var(--ink); }}
.s11-role {{ width: 228px; color: var(--body); }}
.s11-desc {{ color: var(--body); }}
.s11-pct {{ width: 100px; text-align: center; font-weight: 700; font-size: 13.5pt; color: {hex_color('emerald')}; white-space: nowrap; }}

.thanks-card {{
  margin-top: 26px;
  height: 184px;
  background: var(--cover);
  display: flex;
  align-items: stretch;
}}
.thanks-rule {{ width: 9px; background: {hex_color('emerald_bright')}; flex-shrink: 0; }}
.thanks-inner {{
  flex: 1;
  padding: 28px 42px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 18px;
}}
.thanks-title {{ font-size: 26pt; font-weight: 700; color: #FFFFFF; }}
.thanks-bottom {{ display: flex; justify-content: space-between; align-items: baseline; }}
.thanks-sub {{ font-size: 16pt; color: {hex_color('cover_sub')}; }}
.thanks-team {{ font-size: 13.5pt; color: {hex_color('cover_muted')}; }}

/* Backup B1 / B2 */
.b1-grid {{ display: grid; grid-template-columns: 576px 576px; gap: 20px; flex: 1; align-items: stretch; }}
.b1-left {{ display: flex; flex-direction: column; justify-content: space-between; gap: 14px; }}
.b1-tbl {{ font-size: 10.5pt; }}
.b1-tbl th, .b1-tbl td {{ padding: 8px 6px; white-space: nowrap; }}
.b1-tbl tbody tr:nth-child(even) {{ background: {hex_color('slate_soft')}; }}
.b1-tbl tbody tr.row-total {{ background: {hex_color('blue_soft')}; }}
.ci-panel {{
  background: var(--white);
  border: 1px solid var(--border);
  border-left: 6px solid {hex_color('blue')};
  padding: 12px 16px;
  flex: 1;
  display: flex;
  align-items: center;
}}
.ci-list {{ font-size: 11pt; gap: 8px; line-height: 1.30; color: var(--body); }}
.b1-right, .b2-left {{ display: flex; flex-direction: column; align-items: center; justify-content: center; }}
.img-b1 {{ width: 576px; height: 475px; object-fit: contain; display: block; }}
.img-b2 {{ width: 595px; height: 475px; object-fit: contain; display: block; }}
.img-cap {{ margin-top: 8px; font-size: 10.8pt; color: var(--muted); text-align: center; }}

.b2-grid {{ display: grid; grid-template-columns: 595px 557px; gap: 20px; flex: 1; align-items: stretch; }}
.b2-right {{
  background: var(--white);
  border: 1px solid var(--border);
  border-left: 6px solid var(--slate);
  padding: 20px 22px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.b2-item {{ font-size: 12.6pt; line-height: 1.34; color: var(--body); }}
.b2-item strong {{ color: var(--ink); }}

/* Collapsible Speaker Notes & Floating Nav (Hidden in Print/PDF) */
.speaker-note {{
  display: none;
  width: 1280px;
  background: #FFFBEB;
  border: 1px solid #F59E0B;
  border-radius: 8px;
  padding: 12px 18px;
  font-size: 13.5px;
  line-height: 1.55;
  color: #78350F;
}}
.note-label {{ font-weight: 700; margin-bottom: 4px; color: #92400E; }}
body.show-notes .speaker-note {{ display: block; }}

.nav-bar {{
  position: fixed;
  right: 20px;
  bottom: 18px;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(15, 23, 42, 0.92);
  border: 1px solid rgba(148, 163, 184, 0.3);
  border-radius: 999px;
  padding: 6px 12px;
  color: #F8FAFC;
  font-size: 13px;
}}
.nav-bar button {{
  background: transparent;
  color: #F8FAFC;
  border: 1px solid rgba(148, 163, 184, 0.35);
  border-radius: 999px;
  padding: 5px 12px;
  font-size: 12.5px;
  font-weight: 700;
  cursor: pointer;
  font-family: var(--sans);
}}
.nav-bar button:hover {{ background: rgba(255, 255, 255, 0.14); }}
.nav-counter {{ min-width: 72px; text-align: center; font-variant-numeric: tabular-nums; color: #CBD5E1; }}

@media print {{
  body {{ background: #FFFFFF; padding: 0; gap: 0; }}
  .slide-unit {{ gap: 0; }}
  .slide {{ box-shadow: none; margin: 0; }}
  .slide-unit:last-child .slide {{ page-break-after: auto; break-after: auto; }}
  .nav-bar, .speaker-note {{ display: none !important; }}
}}
</style>
</head>
<body>
{''.join(units)}
<div class="nav-bar">
  <button id="btn-prev" title="上一页 (←)">← 上一页</button>
  <span class="nav-counter" id="nav-counter">01 / {len(slides):02d}</span>
  <button id="btn-next" title="下一页 (→)">下一页 →</button>
  <button id="btn-notes" title="切换演讲者备注 (N)">备注 (N)</button>
</div>
<script>
(function () {{
  const units = Array.from(document.querySelectorAll('.slide-unit'));
  const counter = document.getElementById('nav-counter');
  let cur = 0;

  function updateCounter(idx) {{
    cur = Math.max(0, Math.min(units.length - 1, idx));
    const id = units[cur].getAttribute('data-id') || '';
    counter.textContent = id + ' (' + String(cur + 1).padStart(2, '0') + '/' + String(units.length).padStart(2, '0') + ')';
  }}

  function goTo(idx) {{
    updateCounter(idx);
    units[cur].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}

  document.getElementById('btn-prev').addEventListener('click', () => goTo(cur - 1));
  document.getElementById('btn-next').addEventListener('click', () => goTo(cur + 1));
  document.getElementById('btn-notes').addEventListener('click', () => document.body.classList.toggle('show-notes'));

  document.addEventListener('keydown', (ev) => {{
    if (ev.key === 'ArrowRight' || ev.key === 'PageDown') {{ ev.preventDefault(); goTo(cur + 1); }}
    else if (ev.key === 'ArrowLeft' || ev.key === 'PageUp') {{ ev.preventDefault(); goTo(cur - 1); }}
    else if (ev.key === 'n' || ev.key === 'N') {{ ev.preventDefault(); document.body.classList.toggle('show-notes'); }}
  }});

  const io = new IntersectionObserver((entries) => {{
    entries.forEach((en) => {{
      if (en.isIntersecting) updateCounter(Number(en.target.getAttribute('data-index') || 0));
    }});
  }}, {{ threshold: 0.55 }});
  units.forEach((u) => io.observe(u));
  updateCounter(0);
}})();
</script>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    print(f"[OK] Generated {out_path} ({len(slides)} slides)")


# ---------------------------------------------------------------------------
# PDF Export via Headless Chrome / Edge
# ---------------------------------------------------------------------------
def _find_browser() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        shutil.which("google-chrome"),
        shutil.which("msedge"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise RuntimeError("No Chrome or Edge browser found.")


def export_html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    browser = _find_browser()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=3000",
        f"--print-to-pdf={pdf_path.resolve()}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"PDF export failed (rc={proc.returncode}): {proc.stderr.strip()}")
    print(f"[OK] Generated {pdf_path} via {Path(browser).name} ({pdf_path.stat().st_size:,} bytes)")


# ---------------------------------------------------------------------------
# Standalone Speech Script (100% Synced with PPTX & HTML Speaker Notes)
# ---------------------------------------------------------------------------
def generate_speech_script(slides: list[SlideSpec], out_path: Path) -> None:
    lines: list[str] = [
        "# Spec or Vibe? · 课堂汇报口播稿",
        "",
        "> **主讲结构**：11 页核心汇报（目标总时长 ≤ 8 分钟），自然中场分段位于 **Slide 07 → Slide 08**（支持单人或双人接力），另附 **2 页 Q&A 备用页（B1–B2）** 参考要点。",
        "",
        "---",
        "",
        "## Part 1 · 问题引入、实验设计、全量总览与前两项核心发现（Slide 01 – Slide 07）",
        "",
    ]

    for spec in slides:
        if spec.slide_id == "S08":
            lines.extend([
                "---",
                "",
                "<!-- 自然中场分段：可单人直接顺读，或由此切至第二位主讲人 -->",
                "",
                "## Part 2 · 步骤拆解、失败机理、研究总结与致谢（Slide 08 – Slide 11）",
                "",
            ])
        elif spec.slide_id == "B1":
            lines.extend([
                "---",
                "",
                "## Q&A 备用页参考要点（Backup B1 – B2，按提问按需调用）",
                "",
            ])

        lines.append(f"### {spec.script_heading}（{spec.page_label}）")
        lines.append("")
        lines.append(spec.notes)
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Generated {out_path}")


# ---------------------------------------------------------------------------
# Asset Integrity Check & Main Entrypoint
# ---------------------------------------------------------------------------
def verify_assets() -> None:
    missing: list[str] = []
    for fname, (exp_w_in, exp_h_in) in REQUIRED_ASSETS.items():
        fp = ASSETS_DIR / fname
        if not fp.exists():
            missing.append(fname)
            continue
        with fp.open("rb") as f:
            header = f.read(24)
        w_px, h_px = struct.unpack(">II", header[16:24])
        exp_ratio = exp_w_in / exp_h_in
        got_ratio = w_px / h_px
        if abs(got_ratio - exp_ratio) > 0.03:
            print(f"[WARN] Aspect mismatch for {fname}: {w_px}x{h_px} vs {exp_w_in}x{exp_h_in}")
    if missing:
        raise FileNotFoundError(f"Missing required v3 assets in {ASSETS_DIR}: {', '.join(missing)}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    verify_assets()
    stats = load_live_stats()
    slides = build_slides_model(stats)

    pptx_path = OUT_DIR / "slides.pptx"
    html_path = OUT_DIR / "slides.html"
    pdf_path = OUT_DIR / "slides.pdf"
    script_path = OUT_DIR / "speech_script.md"

    generate_pptx(slides, pptx_path)
    generate_html(slides, html_path)
    export_html_to_pdf(html_path, pdf_path)
    generate_speech_script(slides, script_path)

    print(f"\n[DONE] Built presentation/v3/ ({len(slides)} slides, {stats['total_runs_all']} cloud runs).")


if __name__ == "__main__":
    main()

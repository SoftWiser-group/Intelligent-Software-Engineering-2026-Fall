# -*- coding: utf-8 -*-
"""8 分钟答辩 PPT。13 页，纯结果对比，学术口吻。"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(r"E:\Repo\agent-exp")
PROBES = ROOT / "probes"
OUT = ROOT / "deliverables" / "Spec还是Vibe_8分钟汇报.pptx"

NAVY = RGBColor(0x14, 0x30, 0x4F)
INK = RGBColor(0x1B, 0x1F, 0x24)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0xD9, 0x6B, 0x1E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD = RGBColor(0xF3, 0xF6, 0xFA)
LINE = RGBColor(0xD5, 0xDD, 0xE8)
PALE = RGBColor(0xC9, 0xD6, 0xEE)

W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.85)
CONTENT_W = W - MARGIN * 2
TOTAL = 13

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
BLANK = prs.slide_layouts[6]


def _tf(box, text, size, color, bold=False, align=PP_ALIGN.LEFT, line=1.25, space=8):
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_after = Pt(space)
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = "微软雅黑"
    return box


def tb(slide, x, y, w, h, text, size=16, bold=False, color=INK,
       align=PP_ALIGN.LEFT, line=1.25, space=8):
    return _tf(slide.shapes.add_textbox(x, y, w, h), text, size, color, bold, align, line, space)


def rect(slide, x, y, w, h, fill=CARD, rounded=False, line_color=None):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, x, y, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line_color is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line_color; s.line.width = Pt(0.75)
    s.shadow.inherit = False
    if rounded:
        try:
            s.adjustments[0] = 0.05
        except Exception:
            pass
    return s


def footer(slide, num):
    tb(slide, MARGIN, Inches(6.96), Inches(9.0), Inches(0.26),
       "结构化需求对 Coding Agent 产出质量的影响", 9, False, MUTED)
    tb(slide, W - MARGIN - Inches(1.2), Inches(6.96), Inches(1.2), Inches(0.26),
       f"{num:02d} / {TOTAL}", 9, False, MUTED, PP_ALIGN.RIGHT)


def head(slide, kicker, title, num):
    rect(slide, 0, 0, W, Inches(0.09), fill=NAVY)
    tb(slide, MARGIN, Inches(0.62), CONTENT_W, Inches(0.3), kicker, 11, True, ACCENT)
    tb(slide, MARGIN, Inches(0.98), CONTENT_W, Inches(0.62), title, 26, True, NAVY, line=1.1)
    rect(slide, MARGIN, Inches(1.72), Inches(1.1), Inches(0.045), fill=ACCENT)
    footer(slide, num)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def numcard(slide, x, y, w, h, num, title, body, size=12.5):
    rect(slide, x, y, w, h, fill=CARD, rounded=True)
    tb(slide, x + Inches(0.26), y + Inches(0.2), Inches(0.9), Inches(0.3), num, 12, True, ACCENT)
    tb(slide, x + Inches(0.26), y + Inches(0.5), w - Inches(0.52), Inches(0.34), title, 15.5, True, NAVY)
    tb(slide, x + Inches(0.26), y + Inches(0.92), w - Inches(0.52), h - Inches(1.05), body, size, False, INK, line=1.3)


def table(slide, x, y, w, cols, rows, col_w=None, size=12.5, row_h=0.44, bold_first=True):
    shape = slide.shapes.add_table(len(rows) + 1, len(cols), x, y, w, Inches(row_h) * (len(rows) + 1))
    t = shape.table
    if col_w:
        total = sum(col_w)
        for i, cw in enumerate(col_w):
            t.columns[i].width = Emu(int(w * cw / total))
    for i, c in enumerate(cols):
        cell = t.cell(0, i)
        cell.text = ""
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.1)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = c
        r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = "微软雅黑"
    for ri, row in enumerate(rows, start=1):
        for ci, v in enumerate(row):
            cell = t.cell(ri, ci)
            cell.text = ""
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if ri % 2 else CARD
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.1)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(v)
            r.font.size = Pt(size)
            r.font.bold = (ci == 0 and bold_first)
            r.font.color.rgb = INK
            r.font.name = "微软雅黑"
    return t


# ------------------------------------------------------------------ 01 封面
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, fill=NAVY)
rect(s, 0, 0, Inches(0.16), H, fill=ACCENT)
tb(s, Inches(1.25), Inches(1.75), Inches(10), Inches(0.3),
   "Track 1   基于 Coding Agent 的软件开发流程", 13, False, PALE)
tb(s, Inches(1.25), Inches(2.35), Inches(10.5), Inches(1.7),
   "结构化需求对 Coding Agent\n产出质量的影响", 38, True, WHITE, line=1.28)
rect(s, Inches(1.28), Inches(4.5), Inches(1.3), Inches(0.05), fill=ACCENT)
tb(s, Inches(1.25), Inches(4.85), Inches(10), Inches(0.4),
   "基于 3D 高斯点云编辑器的两臂对照实验", 19, False, PALE)
tb(s, Inches(1.25), Inches(6.15), Inches(10), Inches(0.35),
   "研究问题 · 实验设计 · 结果对比 · 结论", 12, False, RGBColor(0x8E, 0xA4, 0xC6))
notes(s, "各位老师好。我汇报的题目是《结构化需求对 Coding Agent 产出质量的影响》。研究采用两臂对照设计：在同一任务、同一模型、"
         "同一时间预算下，分别以规格驱动和直接实现两种方式完成开发，再用统一的指标体系比较两者的产出。")

# ------------------------------------------------------------------ 02 背景
s = prs.slides.add_slide(BLANK)
head(s, "研究背景", "智能体已具备端到端交付能力，流程组织方式仍缺少对照证据", 2)
cw3 = Inches(3.62)
gap = Inches(0.28)
cards = [
    ("01", "应用现状", "编码智能体已能独立完成中等规模的模块。研究关注点从“能否实现”转向“如何组织开发流程”。"),
    ("02", "规格驱动的做法", "主张在实现之前明确需求、验收标准与技术方案，以提高产出的一致性与可维护性。"),
    ("03", "证据缺口", "现有结论多来自经验总结与个案描述，缺少同一任务、同一模型、同一预算下的直接比较。"),
]
for i, (n, t, b) in enumerate(cards):
    numcard(s, MARGIN + i * (cw3 + gap), Inches(2.1), cw3, Inches(2.5), n, t, b)
rect(s, MARGIN, Inches(4.95), CONTENT_W, Inches(0.68), fill=RGBColor(0xFB, 0xF0, 0xE6), rounded=True)
tb(s, MARGIN + Inches(0.3), Inches(5.12), CONTENT_W - Inches(0.6), Inches(0.34),
   "本研究在受控条件下比较两种流程的产出，给出可复现的对照结果。", 14, True, RGBColor(0x8A, 0x45, 0x13))
notes(s, "近年来编码智能体已经能够端到端完成中等规模的软件模块，研究关注点因此从“能否实现”转向“如何组织开发流程”。"
         "规格驱动的做法主张在实现前明确需求与验收标准，以提高产出的一致性与可维护性。但这类结论多来自经验总结，"
         "缺少在同一任务、同一模型、同一预算下的直接比较。本研究试图提供这样一组对照数据。")

# ------------------------------------------------------------------ 03 问题
s = prs.slides.add_slide(BLANK)
head(s, "研究问题", "两个研究问题与两个假设", 3)
qw = Inches(5.72)
numcard(s, MARGIN, Inches(2.0), qw, Inches(1.75), "RQ1", "规格说明是否提高产出质量",
        "在任务与预算固定的条件下，先写规格再实现，产出质量是否更高。")
numcard(s, MARGIN + qw + gap, Inches(2.0), qw, Inches(1.75), "RQ2", "差异体现在哪一类指标",
        "差异落在功能、稳定性、性能或可维护性，四者含义不同。")
numcard(s, MARGIN, Inches(3.95), qw, Inches(1.75), "H1", "规格臂在功能与可维护性上更优",
        "来源于主流实践的主张，是本研究的主要检验对象。")
numcard(s, MARGIN + qw + gap, Inches(3.95), qw, Inches(1.75), "H2", "两臂总耗时无显著差异",
        "若规格流程耗时显著更长，其质量收益需要相应折算。")
tb(s, MARGIN, Inches(5.95), CONTENT_W, Inches(0.4),
   "评价指标与中止规则在实验开始前确定，中途不做调整。", 12.5, False, MUTED)
notes(s, "研究提出两个问题。第一，在任务与预算固定的条件下，引入规格说明是否提高产出质量。第二，若存在差异，差异体现在哪一类指标上。"
         "对应的两个假设是：规格臂在功能完整度与可维护性上更优；两臂总耗时无显著差异。为使假设可被否证，评价指标与中止规则在实验开始前确定。")

# ------------------------------------------------------------------ 04 什么是 3DGS
s = prs.slides.add_slide(BLANK)
head(s, "实验任务（一）", "3D 高斯点云：一种非网格的场景表示", 4)
lay = [
    ("表示方式", "场景由数百万个各向异性的高斯椭球构成。每个高斯带有位置、协方差（缩放与旋转）、不透明度与球谐颜色系数。"),
    ("数据规模", "本任务每个场景 50 万个高斯。INRIA 格式下每个高斯 62 个浮点数、248 字节，单个文件约 118 MB。"),
    ("与网格的区别", "没有面片与拓扑，无法按三角形索引编辑；也没有深度缓冲可直接利用，遮挡必须由排序保证。"),
]
for i, (t, b) in enumerate(lay):
    y = Inches(1.95) + i * Inches(1.05)
    tb(s, MARGIN, y, Inches(1.45), Inches(0.3), t, 12.5, True, ACCENT)
    tb(s, MARGIN + Inches(1.55), y - Inches(0.03), Inches(10.4), Inches(0.95), b, 13, False, INK, line=1.32)

# 渲染流程条
steps = ["3D 高斯", "投影到屏幕\n求二维协方差", "按深度排序", "由远及近\nalpha 混合"]
sw = Inches(2.55)
sy = Inches(5.12)
for i, st in enumerate(steps):
    x = MARGIN + i * (sw + Inches(0.42))
    rect(s, x, sy, sw, Inches(1.05), fill=CARD if i % 2 == 0 else RGBColor(0xE9, 0xEF, 0xF7), rounded=True)
    tb(s, x + Inches(0.1), sy + Inches(0.12), sw - Inches(0.2), Inches(0.85), st, 11.5, True, NAVY,
       PP_ALIGN.CENTER, line=1.35)
    if i < 3:
        tb(s, x + sw + Inches(0.06), sy + Inches(0.28), Inches(0.32), Inches(0.4), "→", 18, True, ACCENT, PP_ALIGN.CENTER)
tb(s, MARGIN, Inches(6.3), CONTENT_W, Inches(0.45),
   "渲染管线　·　给定库仅暴露整场景接口，逐高斯的投影、排序与混合需自行实现", 10.5, True, MUTED)
notes(s, "实验任务是浏览器端的三维高斯点云编辑器。先说清这类数据是什么。三维高斯点云用一组各向异性的高斯椭球表示场景，"
         "每个高斯带有位置、协方差、不透明度和球谐颜色系数。本任务每个场景 50 万个高斯，按 INRIA 格式每个占 248 字节，约 118 兆。"
         "它和网格最大的区别是没有拓扑，无法按三角形索引编辑；也没有现成的深度缓冲可用，遮挡必须靠排序保证。"
         "渲染流程是：三维高斯投影到屏幕并求出二维协方差，按深度排序，再由远及近做 alpha 混合。")

# ------------------------------------------------------------------ 05 编辑器功能
s = prs.slides.add_slide(BLANK)
head(s, "实验任务（二）", "编辑器功能与实现要求", 5)
table(s, MARGIN, Inches(1.95), Inches(6.5),
      ["功能", "说明"],
      [["载入场景", "解析 .ply 并为两个图层建立独立数据"],
       ["图层显隐", "两个场景可各自显示或隐藏"],
       ["矩形框选", "在画布上拖出选区"],
       ["删除选区", "移除选中的高斯"],
       ["撤销 / 重做", "至少 10 步历史，可回到初态"],
       ["整体缩放", "每次 0.5 倍，可重置"]],
      col_w=[1.6, 4.6], size=11, row_h=0.42)
reqs = [
    ("渲染器自研", "给定库不暴露逐高斯接口，投影、排序与混合须自行实现；编辑后还需重建缓冲。"),
    ("逐点编辑", "删改只能落在单个高斯上，无法按面片批处理。"),
    ("排序与性能", "每帧按深度重排，双图层 100 万高斯，排序与上传是主要瓶颈。"),
]
yy = Inches(5.0)
for t, b in reqs:
    tb(s, MARGIN, yy, Inches(0.95), Inches(0.28), t, 10.5, True, ACCENT)
    tb(s, MARGIN + Inches(1.05), yy - Inches(0.02), Inches(5.35), Inches(0.55), b, 11, False, INK, line=1.25)
    yy += Inches(0.62)
s.shapes.add_picture(str(PROBES / "pose-vibe" / "ui.png"), Inches(7.55), Inches(1.95), width=Inches(4.95))
tb(s, Inches(7.55), Inches(4.9), Inches(4.95), Inches(0.3),
   "两图层同时载入，合计 100 万高斯", 10.5, False, MUTED)
notes(s, "由此对编辑器提出三项要求。第一是逐点编辑：点云没有拓扑，删改只能落在单个高斯上。第二是深度排序：半透明混合要求每帧按深度排序，"
         "否则遮挡关系会随视角变化。第三是性能：双图层合计 100 万高斯，排序与显存上传都可能成为瓶颈。功能上需要支持载入场景、图层显隐、"
         "矩形框选、删除选区、撤销重做与整体缩放。")

# ------------------------------------------------------------------ 06 设置
s = prs.slides.add_slide(BLANK)
head(s, "实验设置", "两臂的输入完全一致，仅工作方式不同", 6)
table(s, MARGIN, Inches(1.98), CONTENT_W,
      ["项目", "规格臂", "直接臂"],
      [["任务简报", "同一份，逐字一致", "同一份，逐字一致"],
       ["第一步", "撰写 SPEC：需求拆解、验收标准、技术方案", "直接实现"],
       ["迭代依据", "按自定验收标准逐条闭合", "依据运行结果调整"],
       ["预算与模型", "20 分钟，同一模型，零上下文", "完全一致"],
       ["资源", "50 万高斯场景，独立仓库与独立会话", "完全一致"]],
      col_w=[1.5, 4.8, 3.6], size=12.5, row_h=0.5)
rect(s, MARGIN, Inches(5.05), CONTENT_W, Inches(0.62), fill=RGBColor(0xFB, 0xF0, 0xE6), rounded=True)
tb(s, MARGIN + Inches(0.3), Inches(5.21), CONTENT_W - Inches(0.6), Inches(0.32),
   "唯一变量：实现之前是否撰写规格说明。验收阈值不写入简报，避免针对判据优化。", 13.5, True, RGBColor(0x8A, 0x45, 0x13))
notes(s, "两臂使用同一份任务简报、同一模型、相同的 20 分钟预算，各自在独立的仓库与会话中完成。唯一差异是工作方式："
         "规格臂先撰写规格文档，包含需求拆解、验收标准与技术方案；直接臂不撰写文档，直接实现。"
         "为避免针对判据优化，验收阈值未写入任务简报。")

# ------------------------------------------------------------------ 07 指标
s = prs.slides.add_slide(BLANK)
head(s, "评价指标", "四个维度加权，合计 100 分", 7)
table(s, MARGIN, Inches(1.98), Inches(6.4),
      ["维度", "权重", "测量内容"],
      [["功能", "35", "17 项自动化验收"],
       ["稳定性", "25", "8 项故障注入"],
       ["性能", "15", "帧间隔 p95、首帧"],
       ["可维护", "25", "接力测试"]],
      col_w=[1.1, 0.8, 2.6], size=12.5, row_h=0.52)
tb(s, MARGIN, Inches(4.75), Inches(6.4), Inches(1.0),
   "各维度采用 0–100 连续计分，端点设置在合格水平之上，以避免二值判据的饱和。", 12.5, False, MUTED, line=1.4)
rect(s, Inches(7.7), Inches(1.98), Inches(4.7), Inches(3.3), fill=CARD, rounded=True)
tb(s, Inches(8.05), Inches(2.2), Inches(4.0), Inches(0.3), "中止规则（实验前设定）", 13, True, NAVY)
tb(s, Inches(8.05), Inches(2.7), Inches(4.0), Inches(0.85), "Δ < 8 分", 30, True, ACCENT)
tb(s, Inches(8.05), Inches(3.5), Inches(4.0), Inches(0.35), "且越线指标少于 2 项", 12.5, False, INK)
tb(s, Inches(8.05), Inches(4.25), Inches(4.0), Inches(0.6), "→ 终止后续检查点", 12.5, False, INK)
notes(s, "评价采用四个维度加权：功能 35、稳定性 25、性能 15、可维护 25，各维度为 0 到 100 的连续分，"
         "端点设置在合格水平之上，以避免二值判据的饱和。同时预先设定中止规则：第一轮若总分差小于 8 分且越线指标少于两项，则终止后续检查点。")

# ------------------------------------------------------------------ 08 结果一
s = prs.slides.add_slide(BLANK)
head(s, "结果对比（一）", "功能覆盖与运行性能", 8)
table(s, MARGIN, Inches(1.98), CONTENT_W,
      ["指标", "规格臂", "直接臂", "差异"],
      [["自动化验收通过", "17 / 17", "16 / 17", "1 项"],
       ["帧间隔 p95", "7.24 ms", "7.22 ms", "0.02 ms"],
       ["首帧耗时", "1371 ms", "1397 ms", "26 ms"],
       ["接力测试通过", "4 / 4", "4 / 4", "0"],
       ["总耗时", "14.5 min", "13.8 min", "0.7 min"],
       ["总分 S", "100.00", "98.63", "1.37"]],
      col_w=[2.4, 1.9, 1.9, 1.4], size=13, row_h=0.52)
tb(s, MARGIN, Inches(5.9), CONTENT_W, Inches(0.5),
   "功能与性能两项上两臂接近；差异集中在后续两组指标。", 13, False, MUTED)
notes(s, "先看功能与性能。规格臂通过全部 17 项验收，直接臂通过 16 项；帧间隔分别为 7.24 与 7.22 毫秒，首帧为 1371 与 1397 毫秒，"
         "总耗时为 14.5 与 13.8 分钟，总分 100.00 与 98.63。两组在功能覆盖与运行性能上基本持平，差异主要出现在接下来的两组指标。")

# ------------------------------------------------------------------ 09 渲染
s = prs.slides.add_slide(BLANK)
head(s, "结果对比（二）", "渲染的深度顺序", 9)
s.shapes.add_picture(str(PROBES / "fig-render-compare.png"), Inches(0.75), Inches(1.95), width=Inches(7.6))
rr = [
    ("实现差异", "规格臂关闭深度测试与深度写入，采用普通混合，未实现逐帧排序；直接臂每帧以 16 位计数排序重建索引。"),
    ("观察结果", "同一相机参数下绕目标旋转，规格臂在 6°–12° 之间出现前后关系翻转，直接臂在三个视角下保持一致。"),
    ("影响范围", "该差异决定遮挡关系是否正确，属于渲染正确性，而非画面风格。"),
]
yy = Inches(1.95)
for t, b in rr:
    tb(s, Inches(8.6), yy, Inches(0.95), Inches(0.28), t, 10.5, True, ACCENT)
    tb(s, Inches(8.6), yy + Inches(0.26), Inches(3.9), Inches(1.2), b, 11, False, INK, line=1.3)
    yy += Inches(1.55)
notes(s, "第二组指标是渲染的深度顺序。规格臂的材质关闭了深度测试与深度写入，采用普通混合，代码中没有逐帧排序；"
         "直接臂每帧以 16 位计数排序重建索引，由远及近绘制。在同一相机参数下绕目标旋转，规格臂在 6 到 12 度之间出现前后关系翻转，"
         "直接臂在三个视角下保持一致。这一差异决定遮挡是否正确，属于渲染正确性。")

# ------------------------------------------------------------------ 10 画面与界面
s = prs.slides.add_slide(BLANK)
head(s, "结果对比（三）", "画面质量与界面完整度", 10)
s.shapes.add_picture(str(PROBES / "ui-compare.png"), Inches(0.72), Inches(1.95), width=Inches(6.2))
table(s, Inches(7.35), Inches(1.98), Inches(5.05),
      ["图像指标", "规格臂", "直接臂"],
      [["饱和度中位数", "0.263", "0.640"],
       ["对比度", "0.134", "0.180"],
       ["亮部占比", "22.8%", "4.8%"]],
      col_w=[1.9, 1.0, 1.0], size=12, row_h=0.42)
tb(s, Inches(7.35), Inches(3.92), Inches(0.9), Inches(0.28), "画面", 11, True, ACCENT)
tb(s, Inches(8.3), Inches(3.89), Inches(4.1), Inches(1.0),
   "错误混合顺序使半透明层反复叠加，背景亮度升高、饱和度下降。", 11, False, INK, line=1.3)
tb(s, Inches(7.35), Inches(4.95), Inches(0.9), Inches(0.28), "界面", 11, True, ACCENT)
tb(s, Inches(8.3), Inches(4.92), Inches(4.1), Inches(1.2),
   "直接臂具备面板容器、分组标题、状态指示与控件禁用态；规格臂四项均未实现。", 11, False, INK, line=1.3)
notes(s, "第三组是画面质量与界面完整度。非背景像素的饱和度中位数为 0.263 与 0.640，亮部占比为 22.8% 与 4.8%，"
         "该差异与前一组同源：错误的混合顺序使半透明层反复叠加。界面方面，直接臂具备面板容器、分组标题、状态指示与控件禁用态，"
         "规格臂四项均未实现。")

# ------------------------------------------------------------------ 11 汇总
s = prs.slides.add_slide(BLANK)
head(s, "结果汇总", "六个维度，各有胜负", 11)
table(s, MARGIN, Inches(1.95), CONTENT_W,
      ["维度", "规格臂", "直接臂", "占优"],
      [["功能覆盖", "17 / 17", "16 / 17", "规格臂"],
       ["运行性能", "7.24 ms / 1371 ms", "7.22 ms / 1397 ms", "持平"],
       ["渲染深度顺序", "未实现排序", "每帧计数排序", "直接臂"],
       ["画面饱和度", "0.263", "0.640", "直接臂"],
       ["界面完整度", "0 / 4 项", "4 / 4 项", "直接臂"],
       ["接力测试", "4 / 4", "4 / 4", "持平"],
       ["工程文档", "SPEC + 19 项验收 + 压测脚本", "交付说明", "规格臂"]],
      col_w=[1.6, 3.4, 3.2, 1.2], size=12, row_h=0.45)
tb(s, MARGIN, Inches(5.72), CONTENT_W, Inches(0.5),
   "两臂均未使用给定的高斯渲染库，自行实现了投影与绘制；差异在于是否逐帧排序。", 12, False, MUTED)
notes(s, "把六个维度放在一起看，两臂各有优势：规格臂在功能覆盖与工程文档上占优；直接臂在渲染深度顺序、画面质量与界面完整度上占优；"
         "运行性能与接力测试基本持平。")

# ------------------------------------------------------------------ 12 成因
s = prs.slides.add_slide(BLANK)
head(s, "结果分析", "两种优势来自不同的反馈信号", 12)
colw = Inches(5.62)
rect(s, MARGIN, Inches(1.95), colw, Inches(3.2), fill=CARD, rounded=True)
tb(s, MARGIN + Inches(0.3), Inches(2.15), colw - Inches(0.6), Inches(0.35), "规格臂：按条目收敛", 16, True, NAVY)
tb(s, MARGIN + Inches(0.3), Inches(2.55), colw - Inches(0.6), Inches(2.4),
   "反馈信号是自行列出的验收条目。\n\n要求先被写成可勾选的清单，再逐条闭合，因此功能覆盖完整（17/17），并留下规格文档与自建验收工具。\n\n"
   "条目之外的项不在视野内：渲染顺序与界面状态未被要求，也就未被实现。", 12, False, INK, line=1.45)
rect(s, MARGIN + colw + gap, Inches(1.95), colw, Inches(3.2), fill=CARD, rounded=True)
tb(s, MARGIN + colw + gap + Inches(0.3), Inches(2.15), colw - Inches(0.6), Inches(0.35), "直接臂：按画面收敛", 16, True, NAVY)
tb(s, MARGIN + colw + gap + Inches(0.3), Inches(2.55), colw - Inches(0.6), Inches(2.4),
   "反馈信号是每次运行后的画面。\n\n深度顺序、配色与控件状态在预览中直接可见，问题一出现就被修正，因此可见效果完成度更高。\n\n"
   "未被要求列举的产出（文档、自建验收）相应较弱。", 12, False, INK, line=1.45)
rect(s, MARGIN, Inches(5.45), CONTENT_W, Inches(0.68), fill=RGBColor(0xFB, 0xF0, 0xE6), rounded=True)
tb(s, MARGIN + Inches(0.3), Inches(5.62), CONTENT_W - Inches(0.6), Inches(0.34),
   "同一份任务，两种反馈信号把实现推向了不同的完成度分布。", 14, True, RGBColor(0x8A, 0x45, 0x13))
notes(s, "两臂的优势可以从反馈信号解释。规格臂的反馈是它自己列出的验收条目：要求先被写成可勾选的清单，再逐条闭合，"
         "因此功能覆盖完整，并留下了规格文档与自建验收工具；但条目之外的渲染顺序与界面状态不在视野内。"
         "直接臂的反馈是每次运行后的画面：深度顺序、配色与控件状态在预览中直接可见，问题一出现就被修正，因此可见效果完成度更高；"
         "而未被要求列举的文档与自建验收相对较弱。")

# ------------------------------------------------------------------ 13 结论
s = prs.slides.add_slide(BLANK)
head(s, "结论", "按信号类型选择流程", 13)
concl = [
    ("01", "可列举、可判定的要求", "规格流程更可靠：先定验收条目，覆盖完整、可追溯，适合数据模型、接口与回归测试。"),
    ("02", "需要看才能判断的质量", "直接迭代更有效：以运行结果为反馈，渲染、配色与交互状态能被快速修正。"),
    ("03", "两者的差别不在强弱", "而在于收敛目标不同；把任务按信号类型拆开，比整体二选一更合适。"),
]
for i, (n, t, b) in enumerate(concl):
    y = Inches(1.95) + i * Inches(1.28)
    tb(s, MARGIN, y - Inches(0.03), Inches(0.75), Inches(0.42), n, 20, True, ACCENT)
    tb(s, MARGIN + Inches(0.85), y, Inches(10.5), Inches(0.32), t, 16, True, NAVY)
    tb(s, MARGIN + Inches(0.85), y + Inches(0.34), Inches(10.5), Inches(0.55), b, 12.5, False, INK, line=1.3)
    if i < 2:
        rect(s, MARGIN + Inches(0.85), y + Inches(1.02), Inches(10.2), Inches(0.012), fill=LINE)
rect(s, MARGIN, Inches(5.95), CONTENT_W, Inches(0.65), fill=CARD, rounded=True)
tb(s, MARGIN + Inches(0.3), Inches(6.1), CONTENT_W - Inches(0.6), Inches(0.4),
   "本研究在单一任务、每组一次实验的条件下完成。", 11.5, False, MUTED)
notes(s, "由此得到的结论是：两条流程的差别不在强弱，而在收敛目标不同。凡是能列举成条目、能自动判定的要求，"
         "规格流程更可靠，因为它先定了验收标准；凡是需要看画面才能判断的质量，直接迭代更有效，因为它的反馈就是运行结果。"
         "实践中更合适的做法是按信号类型拆分任务，而不是整体二选一。")

prs.save(OUT)
print(f"[pptx] {OUT}")
print(f"[pptx] 幻灯片 {len(prs.slides)} 页")

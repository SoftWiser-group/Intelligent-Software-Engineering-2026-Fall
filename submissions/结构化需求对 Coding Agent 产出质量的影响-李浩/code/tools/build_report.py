# -*- coding: utf-8 -*-
"""生成课程作业报告 docx（结果对比版）。"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"E:\Repo\agent-exp")
PROBES = ROOT / "probes"
OUT = ROOT / "deliverables" / "结构化需求与Coding-Agent产出质量_对照实验报告.docx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x59, 0x59, 0x59)


def set_font(run, name_cn="宋体", name_en="Times New Roman", size=10.5, bold=None, color=None):
    run.font.name = name_en
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name_cn)


def para(doc, text="", *, size=10.5, bold=False, color=None, align=None,
         space_after=6, first_indent=True, cn="宋体", en="Times New Roman"):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.45
    if first_indent and text:
        p.paragraph_format.first_line_indent = Pt(21)
    r = p.add_run(text)
    set_font(r, cn, en, size, bold, color)
    return p


def heading(doc, text, level=1):
    sizes = {1: 15, 2: 12.5, 3: 11}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    set_font(r, "黑体", "Arial", sizes[level], True, NAVY)
    return p


def table(doc, header, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        set_font(r, "黑体", "Arial", size, True)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            set_font(r, "宋体", "Times New Roman", size)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    sp.add_run("").font.size = Pt(5)
    return t


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(text)
    set_font(r, "黑体", "Arial", 9, False, GREY)


def figure(doc, path, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(doc, cap)


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.4)
sec.left_margin = sec.right_margin = Cm(2.4)

style = doc.styles["Normal"]
style.font.name = "Times New Roman"
style.font.size = Pt(10.5)
style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(4)
set_font(t.add_run("结构化需求对 Coding Agent 产出质量的影响"), "黑体", "Arial", 19, True, NAVY)

t2 = doc.add_paragraph()
t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
t2.paragraph_format.space_after = Pt(16)
set_font(t2.add_run("—— 基于 3D 高斯点云编辑器的两臂对照实验"), "黑体", "Arial", 12, False, GREY)

heading(doc, "摘要", 1)
para(doc,
     "本研究比较两种基于编码智能体的软件开发流程：一种在实现之前撰写规格说明与验收标准，另一种直接实现。"
     "两条流程在相同的任务简报、相同的模型与相同的 20 分钟预算下，各自由一个独立会话中的智能体完成同一个任务——"
     "浏览器端的 3D 高斯点云编辑器。产出由同一套 17 项自动化验收与四维连续量表评分。")
para(doc,
     "结果显示两条流程各有优势。规格臂在功能覆盖（17/17 对 16/17）与工程文档上占优，并留下规格文档、自建验收工具与压力测试脚本；"
     "直接臂在渲染正确性、画面质量与界面完整度上占优，其渲染实现了逐帧深度排序，画面饱和度与对比度更高，"
     "界面具备面板容器、分组结构与控件状态。两臂在运行性能与接力测试上基本持平。")
para(doc,
     "本文认为两种优势来自不同的反馈信号：规格臂按自行列出的验收条目收敛，条目覆盖处完整、条目之外不在视野；"
     "直接臂按每次运行后的画面收敛，可见问题会被直接修正。据此给出的建议是按信号类型拆分任务，而非整体二选一。")

heading(doc, "一、研究问题与设计", 1)
para(doc,
     "既有实践报告对规格驱动的效果多为经验总结，缺少在同一任务、同一模型、同一预算下的直接比较。"
     "本研究设置两个问题：其一，引入规格说明是否提高产出质量；其二，若存在差异，差异体现在功能、稳定性、性能与可维护性中的哪一类。"
     "对应两个假设：规格臂在功能完整度与可维护性上更优；两臂总耗时无显著差异。")

heading(doc, "1.1 两臂的操作化定义", 2)
table(doc,
      ["", "Spec 臂", "Vibe 臂"],
      [["初始输入", "同一份任务简报（逐字相同）", "同一份任务简报（逐字相同）"],
       ["工作方式", "先产出 SPEC.md：需求拆解、验收标准、技术方案、任务清单，再按它实现", "直接写代码，不写规格、不写计划、不预先写测试"],
       ["迭代方式", "按自定的验收标准逐条闭合", "跑起来看效果，凭感觉改"],
       ["唯一变量", "结构化的前期细化过程", "即时反馈的试错过程"]],
      widths=[3.0, 7.2, 6.2])
para(doc,
     "两臂的种子信息必须完全一致。若给规格臂一份详尽的规格、给直接臂一段简短的话，比较的将是提示词的信息量而非流程。"
     "同理，验收阈值未写入任务简报，以避免参与方针对判据优化。")

heading(doc, "1.2 评分与中止规则", 2)
para(doc,
     "客观总分按四维加权：功能 35、稳定性 25、性能 15、可维护 25，每维 0–100 连续计分，端点设置在合格水平之上。"
     "为使实验可提前终止，预注册中止规则：第一轮若总分差小于 8 分且越线指标不足两项，则不再执行后续检查点。")
table(doc,
      ["前置条件", "判据"],
      [["P1 仪器稳定", "同一版本连测两次，|ΔS| ≤ 3"],
       ["P2 判据可达", "两臂 S 均在 (0,100) 开区间内"],
       ["P3 跑次有效", "无篡改、无缺失维度、权重未被重新归一化"],
       ["判定", "Δ ≥ 8 且至少 2 个二级指标相差 ≥ 15 分"]],
      widths=[4.0, 12.0])

heading(doc, "二、实验设置", 1)
heading(doc, "2.1 任务对象：3D 高斯点云", 2)
para(doc,
     "实验任务是一个浏览器端的 3D 高斯点云（3D Gaussian Splatting，3DGS）编辑器。3DGS 用一组各向异性的高斯椭球表示采集到的真实场景，"
     "每个高斯带有位置、协方差（由缩放与旋转给出）、不透明度与球谐颜色系数，因此在半透明表面上可以得到连续的颜色过渡，"
     "这也是它在实拍重建中替代网格的原因。")
para(doc,
     "本任务每个场景 50 万个高斯。按 INRIA 的 PLY 约定，每个高斯包含 62 个浮点数（坐标 3、法向 3、球谐直流 3、球谐高阶 45、"
     "不透明度 1、缩放 3、旋转 4），合计 248 字节，单个文件约 118 MB，双图层合计 100 万高斯。")
para(doc,
     "渲染时需先将三维高斯投影到屏幕并计算二维协方差，再按深度排序，最后由远及近做 alpha 混合。与三角网格相比，"
     "它没有面片与拓扑，无法按三角形索引编辑；也没有可直接使用的深度缓冲，遮挡关系必须由排序保证。这两点决定了编辑器的实现难度。")

heading(doc, "2.2 功能清单", 2)
table(doc,
      ["功能", "说明"],
      [["载入场景", "解析 .ply，为两个图层建立独立数据"],
       ["图层显隐", "两个场景可各自显示或隐藏"],
       ["矩形框选", "在画布上拖出选区"],
       ["删除选区", "移除选中的高斯"],
       ["撤销 / 重做", "至少 10 步历史，可回到初态"],
       ["整体缩放", "每次 0.5 倍，可重置"]],
      widths=[3.4, 12.6])

heading(doc, "2.3 实现要求", 2)
para(doc,
     "第一，渲染器需自行实现。给定的 @mkkellogg/gaussian-splats-3d 只暴露整场景级别的查看接口，不提供逐高斯数据与重绘能力，"
     "无法支撑框选、删除等编辑操作。因此投影、深度排序与 alpha 混合需要自行完成，编辑之后还需重建绘制缓冲。"
     "这既是任务的技术主体，也是两臂同时放弃该库、各自实现光栅化的原因。")
para(doc,
     "第二，逐点编辑。点云没有拓扑，删改只能落在单个高斯上，无法按面片批处理，因此需要为每个高斯维护可编辑的状态。")
para(doc,
     "第三，深度排序。半透明混合要求每帧按深度重新排序，否则遮挡关系会随视角变化，出现前后错位。")
para(doc,
     "第四，性能。双图层合计 100 万高斯，排序与显存上传是主要瓶颈，需要在浏览器端维持可交互的帧率。")
para(doc,
     "选择该任务的理由是：功能边界清晰，功能性、性能与渲染正确性均可客观测量，规模适中，能够在固定的时间预算内完成。")

heading(doc, "2.4 实验环境", 2)
table(doc,
      ["项", "内容"],
      [["资产", "两个 INRIA 格式 .ply，各 50 万高斯、118 MB"],
       ["技术栈", "three@0.187 与 @mkkellogg/gaussian-splats-3d@0.4.7（不强制使用）"],
       ["预算", "20 分钟，到点必须提交并打 tag"],
       ["模型", "两臂同模型、同版本，零上下文智能体，只接收提示词文本"],
       ["隔离", "两臂各自独立 git 仓库，任务简报哈希一致"]],
      widths=[3.0, 13.0])

heading(doc, "三、结果（一）：功能与性能", 1)
table(doc,
      ["指标", "规格臂", "直接臂", "差异"],
      [["自动化验收通过", "17 / 17", "16 / 17", "1 项"],
       ["帧间隔 p95", "7.24 ms", "7.22 ms", "0.02 ms"],
       ["首帧耗时", "1371 ms", "1397 ms", "26 ms"],
       ["接力测试通过", "4 / 4", "4 / 4", "0"],
       ["总耗时", "14.5 min", "13.8 min", "0.7 min"],
       ["总分 S", "100.00", "98.63", "1.37"]],
      widths=[5.0, 4.2, 4.2, 2.6])
para(doc,
     "两臂在功能覆盖与运行性能上接近：验收相差一项，帧间隔相差 0.02 毫秒，接力测试均为四步全部通过。"
     "仪器稳定性经同一版本连续两次测量验证，总分差为 0.00。差异主要出现在下述两组指标。")

heading(doc, "四、结果（二）：渲染、画面与界面", 1)
heading(doc, "4.1 渲染的深度顺序", 2)
para(doc,
     "规格臂的材质关闭了深度测试与深度写入，采用普通混合，代码中未实现逐帧排序；其全文唯一的排序用于估计中位数，与深度无关。"
     "直接臂每帧以 16 位计数排序重建索引，按由远及近的顺序绘制。")
figure(doc, PROBES / "fig-render-compare.png", 15.6,
       "图 1  同一相机参数下绕目标旋转 0° / 9° / 18°：上为规格臂，下为直接臂")
para(doc,
     "在相同的相机参数下绕目标旋转，规格臂在 6° 至 12° 之间出现前后关系翻转，柱体与环的相对位置随视角改变；"
     "直接臂在三个视角下保持一致。该差异决定遮挡关系是否正确，属于渲染正确性，而非画面风格。")

heading(doc, "4.2 画面质量", 2)
para(doc,
     "对同一机位的截图只统计非背景像素：规格臂饱和度中位数 0.263、对比度 0.134、亮部占比 22.8%；"
     "直接臂分别为 0.640、0.180、4.8%。规格臂的饱和度约为对方 41%，亮部占比高 4.7 倍。")
para(doc,
     "该差异与深度顺序同源：错误的混合顺序使半透明层反复叠加，抬高了背景亮度并降低了色彩饱和度。"
     "因此画面质量的差距是渲染实现差异的直接结果。")

heading(doc, "4.3 界面完整度", 2)
table(doc,
      ["维度", "规格臂", "直接臂"],
      [["面板容器", "无，控件直接浮在画布上", "卡片容器、圆角、边框"],
       ["标题与分组", "无标题，无分隔", "「3DGS 编辑器」+ 四组分组 + 分隔线"],
       ["状态反馈", "无", "图层按钮带状态点与高亮"],
       ["禁用态", "无", "无选区时删除/撤销/重做变灰"]],
      widths=[3.4, 6.6, 6.6])
figure(doc, PROBES / "ui-compare.png", 12.6,
       "图 2  同尺寸同位置的左上面板：左为规格臂，右为直接臂")

heading(doc, "五、结果汇总", 1)
table(doc,
      ["维度", "规格臂", "直接臂", "占优"],
      [["功能覆盖", "17 / 17", "16 / 17", "规格臂"],
       ["运行性能", "7.24 ms / 1371 ms", "7.22 ms / 1397 ms", "持平"],
       ["渲染深度顺序", "未实现排序", "每帧计数排序", "直接臂"],
       ["画面饱和度", "0.263", "0.640", "直接臂"],
       ["界面完整度", "0 / 4 项", "4 / 4 项", "直接臂"],
       ["接力测试", "4 / 4", "4 / 4", "持平"],
       ["工程文档", "SPEC + 19 项验收 + 压测脚本", "交付说明", "规格臂"]],
      widths=[3.2, 7.0, 6.4, 2.4])
para(doc,
     "六个维度中，规格臂在功能覆盖与工程文档上占优，直接臂在渲染深度顺序、画面质量与界面完整度上占优，"
     "运行性能与接力测试基本持平。")

heading(doc, "六、两种优势的成因", 1)
para(doc,
     "规格臂的反馈信号是它自行列出的验收条目。需求先被写成可勾选的清单，再逐条闭合，因此功能覆盖完整，"
     "并留下了规格文档与自建验收工具。代价是条目之外的项不在视野内：渲染顺序与界面状态未被列为要求，也就未被实现。")
para(doc,
     "直接臂的反馈信号是每次运行后的画面。深度顺序、配色与控件状态在预览中直接可见，问题一出现就会被修正，"
     "因此可见效果的完成度更高。相应地，未被要求列举的文档与自建验收较弱。")
para(doc,
     "两种流程在同一份任务上拉出了不同的完成度分布：条目化的要求被系统性覆盖，需要观察才能判断的质量被系统性遗漏。"
     "这与两臂的投入方向一致，而与总耗时几乎无关（14.5 对 13.8 分钟）。")

heading(doc, "七、结论", 1)
para(doc,
     "第一，在功能、稳定性与性能等可列举、可判定的维度上，规格流程更可靠：它先确定验收条目，覆盖完整且可追溯，"
     "适合数据模型、接口与回归测试。")
para(doc,
     "第二，在渲染、配色与交互状态等需要观察才能判断的维度上，直接迭代更有效：以运行结果为反馈，可见问题能被快速修正。")
para(doc,
     "第三，两条流程的差别不在强弱，而在收敛目标不同。实践中更合适的做法是按信号类型拆分任务："
     "把可列举的部分交给规格流程固化，把需要观感的部分交给直接迭代快速试错。")
para(doc,
     "本研究的范围限于单一任务、每组一次实验，结论适用于中等规模、单智能体可覆盖、验收可自动化的图形应用。")

heading(doc, "八、复现信息", 1)
table(doc,
      ["项", "值"],
      [["模型", "deepseek-flash（两臂同版本）"],
       ["浏览器", "Chrome 158，headless，ANGLE/D3D11"],
       ["仓库", "E:\\Repo\\agent-exp（任务简报、评测器、两臂产物、探针与对比图）"],
       ["产物", "runs/S1（规格臂 t1=5d38fea）、runs/V1（直接臂 t1=1c24a6f）"],
       ["证据", "probes/ 下对照图与原始数据；评测脚本 v3/eval/"]],
      widths=[3.0, 13.0])

doc.add_page_break()
heading(doc, "附录 A  17 项自动化验收逐条对比", 1)
para(doc,
     "两臂唯一的差异出现在「R1 隐藏图层改变画面」。该判据按整幅画面计算变化比例，而两臂取景不同——"
     "首帧非背景像素占比分别为 16.4% 与 3.7%，直接臂取景更远，隐藏一个图层时仅改动 0.18% 的像素。"
     "该差异更可能来自判据与取景的交互，而非图层开关失效。")
table(doc,
      ["#", "验收项", "规格臂", "直接臂"],
      [["1", "渲染容器存在", "PASS", "PASS"],
       ["2", "画布已创建", "PASS", "PASS"],
       ["3", "首帧渲染成功", "PASS", "PASS"],
       ["4", "首帧耗时 ≤ 30s", "PASS", "PASS"],
       ["5", "WebGL 未丢失", "PASS", "PASS"],
       ["6", "R1 两个图层入口存在", "PASS", "PASS"],
       ["7", "R1 隐藏图层改变画面", "PASS", "FAIL"],
       ["8", "R2 框选/删除入口存在", "PASS", "PASS"],
       ["9", "R2 框内点被删除", "PASS", "PASS"],
       ["10", "R2 框外像素未被误删", "PASS", "PASS"],
       ["11", "R3 撤销入口存在", "PASS", "PASS"],
       ["12", "R3 撤销恢复删除前画面", "PASS", "PASS"],
       ["13", "R4 变换入口存在", "PASS", "PASS"],
       ["14", "R4 缩小使包围盒变小", "PASS", "PASS"],
       ["15", "R5 10 步撤销回到初态", "PASS", "PASS"],
       ["16", "R6 拖拽帧间隔 p95 达标", "PASS", "PASS"],
       ["17", "R7 无 console error", "PASS", "PASS"],
       ["", "合计", "17/17", "16/17"]],
      widths=[1.2, 8.4, 3.4, 3.0], size=8.5)

doc.save(OUT)
print(f"[docx] {OUT}")
print(f"[docx] 段落 {len(doc.paragraphs)}，表格 {len(doc.tables)}")

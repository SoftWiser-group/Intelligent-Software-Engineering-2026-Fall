# -*- coding: utf-8 -*-
"""更新讲稿文档：按新叙事顺序重排，分工改为三人新职责。"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

OUT_DIR = r"D:\deepseek\工具调用的信息优化\06_汇报交付"
OUT = os.path.join(OUT_DIR, "课堂汇报演讲稿与备答_新版.docx")

INK = RGBColor(0x18, 0x26, 0x3A)
BODY = RGBColor(0x4A, 0x55, 0x68)
GREEN = RGBColor(0x51, 0x9D, 0x78)

doc = Document()
sec = doc.sections[0]
sec.top_margin = Cm(2.4); sec.bottom_margin = Cm(2.4)
sec.left_margin = Cm(2.6); sec.right_margin = Cm(2.6)

normal = doc.styles["Normal"]
normal.font.name = "微软雅黑"
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

def set_run(run, size=11, color=BODY, bold=False, font="微软雅黑"):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.bold = bold

def h1(text):
    p = doc.add_paragraph()
    r = p.add_run(text); set_run(r, 18, INK, True)
    p.paragraph_format.space_before = Pt(16); p.paragraph_format.space_after = Pt(8)

def h2(text):
    p = doc.add_paragraph()
    r = p.add_run(text); set_run(r, 14, INK, True)
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(6)

def body(text, indent=False):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.6; p.paragraph_format.space_after = Pt(6)
    if indent: p.paragraph_format.first_line_indent = Pt(22)
    r = p.add_run(text); set_run(r, 11)
    return p

def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.6; p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text); set_run(r, 11)

def make_table(headers, rows, widths=None):
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for i, c in enumerate(tbl.rows[0].cells):
        c.text = ""
        rr = c.paragraphs[0].add_run(headers[i]); set_run(rr, 10.5, RGBColor(255,255,255), True)
    for row in rows:
        cells = tbl.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            rr = cells[i].paragraphs[0].add_run(v); set_run(rr, 10.5)
    return tbl

# 标题
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("工具调用的信息优化 · 课堂汇报配套材料"); set_run(r, 22, INK, True)
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("7 分钟演讲稿 · 教师提问备答 · 三人分工表"); set_run(r, 12, BODY)
meta = doc.add_paragraph(); meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = meta.add_run("配套幻灯片：《工具调用的信息优化 · 课堂汇报》（共 15 页）"); set_run(r, 10, BODY)

# 一、总览
h1("一、演讲总览与时间分配")
body("全场约 7 分钟，叙事顺序为：先介绍实验使用的 Agent、API 与测试数据来源，再讲实验设计，然后给出数据分析（含对照表），最后说明成员分工。建议节奏：开场与工具数据约 1.5 分钟，实验设计约 2 分钟，数据分析约 2.5 分钟，结论与分工约 1 分钟。", True)
make_table(
    ["环节", "对应幻灯片", "建议时长", "主讲要点"],
    [
        ["开场与背景", "P1 · P3", "1 分钟", "题目、场景与研究问题"],
        ["Agent / API / 数据来源", "P2", "0.5 分钟", "框架、模型、本地接口与被测项目日志来源"],
        ["实验设计", "P4–P6", "2 分钟", "样本对照、任务流程判分、固定参数"],
        ["数据分析", "P7–P12", "2.5 分钟", "观测层流程、准确率与 Token、证据保留、对照表、样例、复现"],
        ["结论与分工", "P13–P15", "1 分钟", "结论局限、三人分工、致谢"],
    ],
)

# 二、逐页讲稿
h1("二、逐页演讲稿（可直接照读）")

speech = [
    ("P1　封面", "各位老师、同学好，我们组汇报的题目是《工具调用的信息优化》。这项实验关注一个很实际的问题：让智能体自己去读测试日志时，原始日志会占用大量上下文 Token，我们设计了一个叫 ObsView 的观测层，在把日志交给模型之前先做信息整理。接下来大约七分钟，先介绍实验用的工具和数据，再讲实验设计和数据分析，最后说明分工。"),
    ("P2　Agent、API 与数据来源", "先交代实验用的工具和数据。智能体框架是 mini-SWE-agent 2.4.6，推理模型是本地的 Qwen2.5-Coder 3B，通过 Ollama 本地接口调用，没有走付费云端 API。测试数据来自四个真实开源项目：Click、Pygments、Rich、Werkzeug，共 3,429 个源码文件；35 份 pytest 日志是在临时副本上注入故障后跑真实测试生成的。判分真值用归档的 pytest 独立测试事件，不用模型自己报的结果；每个故障都经过原始、注入、恢复三个阶段核验。"),
    ("P3　背景与问题", "在这类智能体编程任务里，模型不是直接看源码，而是通过工具命令拿到观测，这里的观测就是 pytest 测试日志。如果不加处理，整份日志连同返回码一起进上下文。长日志里通过用例、环境信息和堆栈噪声很多，对本地小模型来说上下文压力不小。所以我们要回答的核心问题是：在不丢失败信息、不降低诊断准确率的前提下，能不能把 Token 用量压下来。"),
    ("P4　实验设计：样本与对照", "实验设计先看样本和对照。样本是 35 份 pytest 日志，来自 Click、Pygments、Rich、Werkzeug 四个真实开源项目，其中 32 份有失败、3 份全通过。故障在源码副本上注入，每个场景都经过原始、注入、恢复三个阶段测试核验。对照分两组：对照组不开 ObsView，模型直接看完整输出；实验组开 ObsView。两道题的原始返回逐字相同，唯一变量就是观测层是否启用。"),
    ("P5　实验设计：任务流程与判分", "任务流程每题每组有两次模型请求。第一步只给读取提示，让模型自己选命令，两组都选了 cat 读取日志。命令返回后经过观测层：对照组是原文，实验组由 ObsView 核查失败数、用例标识、位置和异常后再整理。第二步模型再回答失败数和首个失败函数名。判分用归档的 pytest 测试事件做独立真值，两个答案都对、日志没被改动才算通过；Token 统计两次请求的输入加生成计数。"),
    ("P6　实验设计：模型与参数", "为让两组可比，模型和参数全部固定：Qwen2.5-Coder 3B 配 mini-SWE-agent 2.4.6。温度 0、种子 42，上下文窗口 24,576，每次生成最多 256 Token；ObsView 展示预算 1,200 Token。每题每组只跑一次，两组交替执行；整个实验唯一变量是观测层是否启用。"),
    ("P7　跑实验：观测层流程", "这一页讲观测层做了什么。它只整理工具观测，不会修改或跳过模型的动作。第一步先识别报告类型，核查报告边界、失败数量和用例明细；长日志按原顺序生成函数索引和异常摘要，短日志直接保留原文。整理时保留源码行、异常阶段和原始顺序；重复输出会给出去重提示。判分用的独立测试事件不进模型上下文。"),
    ("P8　结果一：准确率与 Token 对照", "先看总体结果。两组诊断得分都是 35/35，准确率完全持平。总 Token 从 62,898 降到 22,798，省了 40,100，节省率 63.75%。生成 Token 两组都是 1,204，省下来的几乎全部来自输入侧；35 道题每题用量都下降，逐题节省中位数 843 Token。"),
    ("P9　结果二：证据保留与触发", "省 Token 的前提是信息不丢。我们逐条核对失败证据：129 条失败用例的标识、位置和错误首行，在模型观测里都可见，也就是 129/129 保留。触发层面，32 份日志被专项识别处理，占 91.43%；其中 22 份真正生成更短的结构化摘要，占 62.86%。两个问题答对，并不自动等于每条错误细节都保留，这批题目是逐条核对过证据可见性的。"),
    ("P10　数据分析：三类样本对照表", "数据分析先看节省来自哪里。按 ObsView 处理方式把 35 题分成三类，左边是两组 Token 对照，右边是题数和节省量表格。22 题生成结构化摘要，节省 40,048 Token；10 题短日志保留原文，省 40；3 题全部通过，省 12。99.87% 的节省来自长日志摘要；短日志和全通过样本不强行压缩，符合设计预期。"),
    ("P11　典型样例", "用一道题看具体效果，click/formatting，真值是 8 个失败、首个失败函数 test_basic_functionality。对照组答对，用了 2,780 Token；实验组同样答对，只用 823 Token，单题省 70.4%。这道题说明：摘要整理压缩了篇幅，但失败数和首个失败函数这些关键信息都保留了下来。"),
    ("P12　独立复现", "我们还做了第二次独立复现：在 WSL 上从四份源码重新生成日志并运行两组 Agent。复现批次同样是 35/35 全对，总 Token 从 66,826 降到 23,509，节省 64.82%，和第一次趋势一致。复现批次完整展示 123/131 条证据，比第一次略少；两次得分相同不能推断所有错误细节都保留，跨环境的路径和硬件结果也可能不同。"),
    ("P13　结论与局限", "总结一下：在这批日志诊断任务上，ObsView 在保持全部答对的前提下，把输入 Token 降低约六成四，失败证据逐条保留，节省主要来自长日志摘要。边界也要讲清楚：这批日志也用于工具调试，每题每组只跑一次，结论只适用于先读完整报告再回答的流程；我们没有验证未见任务和代码修复成功率。后续可以扩大项目和日志规模、重复运行看稳定性。"),
    ("P14　成员分工", "分工按三人职责划分。实验主题由三个人共同确认，先把研究问题和整体方案对齐。成员 A 负责寻找合适的智能体框架和测试模型，确定可运行的 Agent、模型版本和推理接口；成员 B 负责获取测试数据，调用 API 跑两组测试，保存日志和轨迹。我负责汇总实验材料和数据，整理对照结果、图表和讲稿，并在课堂上汇报。"),
    ("P15　结束页", "我的汇报到这里，感谢各位老师和同学，欢迎提问。如果老师问到具体口径，我们准备了备答材料，包括样本划分、Token 统计方式和证据核对标准。"),
]
for title, text in speech:
    h2(title); body(text, indent=True)

# 三、Q&A
h1("三、教师可能提问与参考回答")
qas = [
    ("Q1　你们的对照组和实验组唯一的差别是什么？怎么保证差异是 ObsView 带来的？",
     "两组使用同一道题、逐字相同的原始命令返回，模型、框架、温度、种子、上下文窗口和生成上限都固定，两组交替先后执行；唯一变量是观测层是否启用。因此 Token 用量与准确率的差异可以归因于 ObsView 的处理方式，而不是模型采样或题目差异。"),
    ("Q2　准确率都是 35/35，为什么还说实验有效？Token 下降会不会只是把关键信息删掉了？",
     "我们同时看两类指标：一是诊断准确率，失败数和首个失败函数名须同时答对；二是失败证据保留，逐条核对用例标识、位置和错误首行是否在观测中可见，结果是 129/129 全部保留。节省集中在长日志摘要题，短日志和全通过样本基本不压缩，说明压缩是有选择性的，不是简单删除关键信息。"),
    ("Q3　失败数和首个失败函数是怎么判分的？为什么要求函数裸名、不带类名和参数？",
     "判分依据是归档的 pytest 独立测试事件，不使用模型自报。模型需要给出失败总数和第一个失败测试的函数裸名，不带类名和参数；全通过时答案为 0 和 none。两个答案都正确、且日志未被改动才算通过。用裸名是为了统一口径，避免参数化用例名里的括号参数影响匹配。"),
    ("Q4　Token 是怎么统计的？展示预算的分词为什么没算进去？",
     "总 Token 累加两次请求中 Ollama 记录的输入计数（prompt_eval_count）和生成计数（eval_count）。ObsView 展示预算使用的分词器单独计数，不参与模型用量，避免把观测层自身的分词开销重复计入模型上下文。"),
    ("Q5　35 道题、每题每组只跑一次，结果可靠吗？有没有随机波动？",
     "我们把温度设为 0、种子固定 42，降低采样随机性；并在 WSL 上做了第二次从源码复现，两次趋势一致：都是 35/35，节省率分别为 63.75% 和 64.82%。但每题每组单次运行确实不能代表稳定性，这也是局限里写明、后续计划重复运行检验的原因。"),
    ("Q6　节省的 63.75% 主要来自哪里？为什么短日志和全通过题几乎不省？",
     "按处理方式分三类：22 题生成结构化摘要，节省 40,048 Token，占总节省量 99.87%；10 题短日志保留原文，节省 40；3 题全部通过，节省 12。短日志原文不超过预算，ObsView 不强行压缩；全通过日志本身信息少，节省主要来自长日志的摘要整理。"),
    ("Q7　你们说证据 129/129 保留，复现批次却是 123/131，这怎么解释？",
     "两次测量是不同批次：报告数据批次完整展示 129/129 条失败证据；WSL 源码复现批次为 123/131，跨环境的路径、对象地址、文件系统能力和模型输出都可能不同。诊断得分相同不等于所有错误细节都被保留，答对两个问题和证据逐条可见是两个不同层面的指标。"),
    ("Q8　这套方法能不能推广到其他任务，比如自动修复代码？",
     "本实验没有验证代码修复成功率，也没有验证未见任务表现，所以不能直接推断修复任务上的收益。当前结论只适用于先读取完整报告、再回答诊断问题的流程；要推广到修复任务，需要在更多项目、更长日志上重复实验，并以修复通过率作为新的评价指标。"),
    ("Q9　ObsView 会不会在摘要时丢失多阶段异常的上下文？",
     "处理规则上要求保留源码行、全部异常阶段和原始顺序，不把多阶段失败压缩成一对错误信息；函数索引只按原顺序列出失败函数名，失败细节仍跟随原记录。实验中 129 条证据的标识、位置和错误首行均可见。摘要仍可能遗漏中间推理细节，这也是后续需要抽样人工复核的部分。"),
    ("Q10　Agent、模型和测试数据分别是怎么选的？",
     "智能体框架与测试模型由成员 A 调研确定，选用 mini-SWE-agent 2.4.6 与本地 Qwen2.5-Coder 3B；测试数据由成员 B 获取并通过 Ollama 本地接口运行两组测试。被测对象选 Click、Pygments、Rich、Werkzeug 四个常用 Python 库，故障通过注入得到，真值来自 pytest 独立事件。"),
]
for q, a in qas:
    h2(q)
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.6; p.paragraph_format.space_after = Pt(6)
    r1 = p.add_run("参考回答："); set_run(r1, 11, GREEN, True)
    r2 = p.add_run(a); set_run(r2, 11)

# 四、分工
h1("四、成员分工")
body("实验主题由三人共同确认，其余职责按成员分工如下（成员 A / B 为占位，汇报前替换为实际姓名）。", True)
make_table(
    ["成员", "职责分工"],
    [
        ["全体三人", "共同确认实验主题、研究问题与整体方案，对齐对照口径与评价标准。"],
        ["成员 A", "寻找合适的智能体框架与测试模型，确定可运行的 Agent、模型版本与推理接口。"],
        ["成员 B", "获取测试数据，调用 API 完成两组测试运行，保存日志、轨迹与工具观测。"],
        ["我（成员 C）", "汇总实验材料与数据，整理对照结果、图表与讲稿，并在课堂上进行汇报。"],
    ],
)
h2("分工说明")
bullet("主题确认阶段三人共同参与；成员 A 偏工具与模型选型，成员 B 偏数据获取与运行，我偏材料汇总、成稿与汇报。")
bullet("各阶段在组内交叉复核：选型结果由成员 B 验证可运行，运行数据由我汇总核对，汇报成稿发群内确认。")
bullet("若实际人数或姓名不同，可按上表职责对应替换，保持“选型—运行—汇总汇报”职责不断档。")

doc.save(OUT)
print("saved:", OUT)

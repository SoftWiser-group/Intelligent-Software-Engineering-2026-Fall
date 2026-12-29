# -*- coding: utf-8 -*-
"""生成课堂汇报 PPT 的逐页 XML，并通过 publish_slide 写入在线幻灯片。"""
import sys
import os
import json

SKILL = r"C:\Users\ASUS\AppData\Local\DoubaoWork\User Data\Default\.doubaowork\agent_mode\workspace\.skills\ppt\scripts"
sys.path.insert(0, SKILL)

from gen_svg_charts import chart_slide
from svg_lib.atomize_svg_to_slide import publish_slide

PRES_ID = "F5VnsfINnlH4qudcgoZc1DSRn0f"
CWD = os.path.dirname(os.path.abspath(__file__))

# 配色（sci_bluegreen 理工学术）
INK = "rgba(24, 38, 58, 1)"      # 标题深蓝
BODY = "rgba(74, 85, 104, 1)"    # 正文灰蓝
GREEN = "rgba(81, 157, 120, 1)"  # 本文/启用
BLUE = "rgba(83, 133, 189, 1)"   # 对照/未启用
LINE = "rgba(216, 224, 232, 1)"
BG = "rgba(252, 252, 250, 1)"
FONT = "微软雅黑"

def wrap(slide_xml, note=None):
    return slide_xml

def note_xml(text):
    if not text:
        return ""
    ps = "".join(f"<p>{t}</p>" for t in text)
    return f"<note><content textType=\"body\" fontSize=\"14\" fontFamily=\"{FONT}\" lineSpacing=\"multiple:1.8\">{ps}</content></note>"

def header(title, kicker, page_no):
    return f"""
    <shape type="text" topLeftX="64" topLeftY="44" width="120" height="22">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{GREEN}" letterSpacing="1"><p>{kicker}</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="70" width="760" height="48">
      <content textType="title" fontSize="30" fontFamily="{FONT}" color="{INK}" bold="true"><p>{title}</p></content>
    </shape>
    <line startX="64" startY="126" endX="896" endY="126"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="860" topLeftY="44" width="36" height="22">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="right"><p>{page_no:02d}</p></content>
    </shape>"""

pages = []

# ---------- 第 1 页 封面 ----------
p1 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    <line startX="64" startY="150" endX="180" endY="150"><border color="{GREEN}" width="3"/></line>
    <shape type="text" topLeftX="64" topLeftY="176" width="832" height="90">
      <content textType="title" fontSize="40" fontFamily="{FONT}" color="{INK}" bold="true" lineSpacing="multiple:1.4"><p>工具调用的信息优化</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="286" width="832" height="60">
      <content textType="body" fontSize="20" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>ObsView 对 SWE-agent 读取 pytest 日志时 Token 用量与诊断准确率的对照实验</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="420" width="500" height="28">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>课程汇报 · 35 题配对对照 · 本地 Qwen2.5-Coder 3B + mini-SWE-agent</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="452" width="500" height="28">
      <content textType="caption" fontSize="14" fontFamily="{FONT}" color="{BODY}"><p>汇报成员：成员 A / 成员 B / 成员 C　　日期：2026 年 12 月</p></content>
    </shape>
  </data>
  {note_xml([
    "各位老师、同学好，我们组汇报的题目是《工具调用的信息优化》。",
    "这项实验关注一个很实际的问题：让智能体自己去读测试日志时，原始日志会占用大量上下文 Token，我们设计了一个叫 ObsView 的观测层，在把日志交给模型之前先做信息整理。",
    "接下来大约七分钟，我们会从实验设计、跑实验、数据分析和汇报分工四个部分展开。",
  ])}
</slide>"""
pages.append(p1)

# ---------- 第 2 页 汇报目录 ----------
p2 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("汇报脉络：从问题到结论", "OUTLINE", 2)}
    <shape type="text" topLeftX="64" topLeftY="170" width="380" height="40">
      <content textType="body" fontSize="18" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>01　背景与研究问题</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="212" width="380" height="30">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>本地小模型读长日志时的上下文压力</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="262" width="380" height="40">
      <content textType="body" fontSize="18" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>02　实验设计</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="304" width="380" height="30">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>样本、对照、任务流程、模型参数与判分口径</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="170" width="380" height="40">
      <content textType="body" fontSize="18" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>03　实验执行与结果分析</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="212" width="380" height="30">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>准确率、Token 节省、证据保留与节省来源</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="262" width="380" height="40">
      <content textType="body" fontSize="18" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>04　结论、局限与分工</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="304" width="380" height="30">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>可推广边界、三人工作量拆分</p></content>
    </shape>
    <line startX="64" startY="384" endX="896" endY="384"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="404" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>核心结论先行：两组诊断准确率均为 35/35，启用 ObsView 后总 Token 下降 63.75%，129 条失败证据全部保留。</p></content>
    </shape>
  </data>
  {note_xml([
    "汇报分四块：先交代背景和我们要回答的问题；再讲实验是怎么设计的；然后看执行结果和数据分析；最后给出结论、局限和组内分工。",
    "这里先把最核心的结论放在前面：两组题都全部答对，开了 ObsView 之后 Token 省了大约六成四，失败证据一条没丢。",
  ])}
</slide>"""
pages.append(p2)

# ---------- 第 3 页 背景与问题 ----------
p3 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("背景：小模型在工具调用中承受大量原始观测", "BACKGROUND", 3)}
    <shape type="text" topLeftX="64" topLeftY="160" width="380" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>场景</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="200" width="380" height="120">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9"><p>SWE-agent 先执行 Shell 命令读取 pytest 日志，再依据工具返回回答诊断问题；未启用优化时，模型收到的是带返回码的完整命令输出。</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="160" width="400" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>问题</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="200" width="400" height="120">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9"><p>长日志里大量通过用例、环境信息和堆栈噪声会挤占上下文；本地小模型上下文窗口有限，原始观测越长，留给推理的空间越少。</p></content>
    </shape>
    <line startX="64" startY="348" endX="896" endY="348"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="372" width="832" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>研究问题</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="412" width="832" height="56">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.8"><p>ObsView 能否在保留失败信息与诊断准确率的前提下，降低本地模型读取测试日志时的 Token 用量？</p></content>
    </shape>
  </data>
  {note_xml([
    "先看背景。在这类智能体编程任务里，模型不是直接看源码，而是通过工具命令拿到观测，这里的观测就是 pytest 测试日志。",
    "如果不加处理，整份日志连同返回码一起进上下文。长日志里通过用例、环境信息和堆栈噪声很多，对本地小模型来说上下文压力不小。",
    "所以我们要回答的核心问题是：在不丢失败信息、不降低诊断准确率的前提下，能不能把 Token 用量压下来。",
  ])}
</slide>"""
pages.append(p3)

# ---------- 第 4 页 实验设计：样本与对照 ----------
p4 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("实验设计：35 份日志，两组配对对照", "DESIGN · 1/3", 4)}
    <shape type="text" topLeftX="64" topLeftY="158" width="380" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>测试样本</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="198" width="380" height="150">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>35 份 pytest 日志，覆盖 Click 8.1.7、Pygments 2.17.2、Rich v13.7.0、Werkzeug 3.0.1 四个项目</p></li>
          <li><p>32 份含失败用例，3 份全部通过</p></li>
          <li><p>35 个场景共 42 处改动，经原始 / 注入 / 恢复三阶段测试核验生成</p></li>
        </ul>
      </content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="158" width="400" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>两组对照（同题同原始返回）</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="198" width="190" height="150">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <p><span color="{BLUE}" bold="true">对照组</span></p>
        <p>未启用 ObsView</p>
        <p>模型收到完整 Shell 输出</p>
      </content>
    </shape>
    <shape type="text" topLeftX="706" topLeftY="198" width="190" height="150">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <p><span color="{GREEN}" bold="true">实验组</span></p>
        <p>启用 ObsView</p>
        <p>观测层整理后再交给模型</p>
      </content>
    </shape>
    <line startX="64" startY="378" endX="896" endY="378"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="400" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>配对设计：同一道题的原始返回逐字相同，唯一变量是观测层是否启用，保证 Token 与准确率差异可归因于处理方式。</p></content>
    </shape>
  </data>
  {note_xml([
    "实验设计第一部分看样本和对照。样本是 35 份 pytest 日志，来自 Click、Pygments、Rich、Werkzeug 四个真实开源项目，其中 32 份有失败、3 份全通过。",
    "故障是在源码副本上注入的，每个场景都经过原始、注入、恢复三个阶段测试核验，确认改动确实导致了对应失败、恢复后又回到通过。",
    "对照分两组：对照组不开 ObsView，模型直接看完整输出；实验组开 ObsView。两道题的原始返回逐字相同，唯一变量就是观测层是否启用。",
  ])}
</slide>"""
pages.append(p4)

# ---------- 第 5 页 实验设计：任务流程与判分 ----------
p5 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("实验设计：两步任务与独立判分", "DESIGN · 2/3", 5)}
    <shape type="text" topLeftX="64" topLeftY="158" width="832" height="30">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>每题每组两次模型请求</p></content>
    </shape>
    <shape type="rect" topLeftX="64" topLeftY="206" width="230" height="96">
      <fill><fillColor color="rgba(83,133,189,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="80" topLeftY="220" width="200" height="70">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">第一步　选择命令</span></p><p>提示读取 build.log，模型自行选择 Shell 命令，两组均选 cat /repo/build.log</p></content>
    </shape>
    <shape type="right-arrow" topLeftX="310" topLeftY="230" width="60" height="48">
      <fill><fillColor color="{LINE}"/></fill>
    </shape>
    <shape type="rect" topLeftX="390" topLeftY="206" width="230" height="96">
      <fill><fillColor color="rgba(81,157,120,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="406" topLeftY="220" width="200" height="70">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">观测层处理</span></p><p>对照组保留原文；实验组核查失败数、用例标识、位置与异常后整理</p></content>
    </shape>
    <shape type="right-arrow" topLeftX="636" topLeftY="230" width="60" height="48">
      <fill><fillColor color="{LINE}"/></fill>
    </shape>
    <shape type="rect" topLeftX="716" topLeftY="206" width="180" height="96">
      <fill><fillColor color="rgba(83,133,189,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="732" topLeftY="220" width="150" height="70">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">第二步　作答</span></p><p>报告失败数与首个失败函数裸名</p></content>
    </shape>
    <line startX="64" startY="338" endX="896" endY="338"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="358" width="832" height="120">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>判分依据：归档的 pytest 独立测试事件，失败数与首个失败函数名须同时答对，且日志未被改动；全通过答案为 0 和 none</p></li>
          <li><p>Token 口径：累加两次请求 Ollama 记录的输入（prompt_eval_count）与生成（eval_count）；展示预算分词不计入模型用量</p></li>
        </ul>
      </content>
    </shape>
  </data>
  {note_xml([
    "任务流程每题每组有两次模型请求。第一步只给读取提示，让模型自己选命令，两组都选了 cat 读取日志。",
    "命令返回后经过观测层：对照组是原文，实验组由 ObsView 核查失败数、用例标识、位置和异常后再整理。第二步模型再回答失败数和首个失败函数名。",
    "判分不看模型自报，而是用归档的 pytest 测试事件做独立真值；两个答案都对、日志没被改动才算通过。Token 统计的是两次请求的输入加生成计数。",
  ])}
</slide>"""
pages.append(p5)

# ---------- 第 6 页 实验设计：模型与参数 ----------
p6 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("实验设计：固定模型与运行参数", "DESIGN · 3/3", 6)}
    <table topLeftX="64" topLeftY="170" width="832" height="220">
      <colgroup><col width="260"/><col width="572"/></colgroup>
      <tr height="44">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}" textAlign="left"><p>项目</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}" textAlign="left"><p>取值</p></content></td>
      </tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>模型</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>本地 Qwen2.5-Coder 3B（Q4_K_M 量化），Ollama 本地推理</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>智能体框架</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>mini-SWE-agent 2.4.6，DefaultAgent</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>采样参数</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>温度 0，种子 42，上下文窗口 24,576，每次生成上限 256 Token</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>观测预算</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>ObsView 展示预算 1,200 Token；每题每组仅运行一次</p></content></td></tr>
    </table>
    <shape type="text" topLeftX="64" topLeftY="418" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>固定温度、种子与生成上限，降低采样波动；两组交替先后执行，日志生成命令与模型读取命令分属两个阶段。</p></content>
    </shape>
  </data>
  {note_xml([
    "为了让两组可比，模型和参数全部固定。推理用本地的 Qwen2.5-Coder 3B，Q4_K_M 量化，框架是 mini-SWE-agent 2.4.6。",
    "温度设为 0、种子固定 42，上下文窗口 24,576，每次生成最多 256 Token；ObsView 的展示预算是 1,200 Token。",
    "每题每组只跑一次，两组交替执行，避免顺序带来的偏差。",
  ])}
</slide>"""
pages.append(p6)

# ---------- 第 7 页 跑实验：ObsView 观测层如何处理 ----------
p7 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("跑实验：ObsView 观测层的处理流程", "RUNNING · 观测层", 7)}
    <shape type="text" topLeftX="64" topLeftY="158" width="832" height="30">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>只整理工具观测，不改动作、不跳过命令；退出码不等于测试成功</p></content>
    </shape>
    <shape type="rect" topLeftX="64" topLeftY="208" width="188" height="104">
      <fill><fillColor color="rgba(83,133,189,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="78" topLeftY="222" width="160" height="78">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">① 识别报告类型</span></p><p>核查报告边界、失败数量与用例明细，区分 pytest / traceback / 全部通过</p></content>
    </shape>
    <shape type="right-arrow" topLeftX="266" topLeftY="232" width="48" height="48"><fill><fillColor color="{LINE}"/></fill></shape>
    <shape type="rect" topLeftX="330" topLeftY="208" width="188" height="104">
      <fill><fillColor color="rgba(81,157,120,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="344" topLeftY="222" width="160" height="78">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">② 长日志摘要</span></p><p>按原顺序生成函数索引与异常摘要，保留用例标识、位置与错误首行</p></content>
    </shape>
    <shape type="right-arrow" topLeftX="532" topLeftY="232" width="48" height="48"><fill><fillColor color="{LINE}"/></fill></shape>
    <shape type="rect" topLeftX="596" topLeftY="208" width="130" height="104">
      <fill><fillColor color="rgba(81,157,120,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="610" topLeftY="222" width="104" height="78">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">③ 短日志</span></p><p>原文保留，不强行压缩</p></content>
    </shape>
    <shape type="right-arrow" topLeftX="742" topLeftY="232" width="48" height="48"><fill><fillColor color="{LINE}"/></fill></shape>
    <shape type="rect" topLeftX="806" topLeftY="208" width="90" height="104">
      <fill><fillColor color="rgba(83,133,189,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="816" topLeftY="222" width="72" height="78">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p><span bold="true">交付模型</span></p><p>仅接收整理后观测</p></content>
    </shape>
    <line startX="64" startY="356" endX="896" endY="356"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="378" width="832" height="80">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>保留源码行、异常阶段与原始顺序，不把多阶段失败压缩成错误的一对信息</p></li>
          <li><p>重复输出做去重提示；独立测试事件只用于判分，不进入模型上下文</p></li>
        </ul>
      </content>
    </shape>
  </data>
  {note_xml([
    "这一页讲实验是怎么跑起来的，重点是 ObsView 观测层做了什么。它只整理工具观测，不会修改或跳过模型的动作。",
    "第一步先识别报告类型，核查报告边界、失败数量和用例明细；长日志按原顺序生成函数索引和异常摘要，短日志直接保留原文。",
    "整理时保留源码行、异常阶段和原始顺序；重复输出会给出去重提示。判分用的独立测试事件不进模型上下文。",
  ])}
</slide>"""
pages.append(p7)

# ---------- 第 8 页 核心结果：准确率与 Token 对照（图表） ----------
chart8 = chart_slide(
    "grouped_bar", 64, 158, 470, 300,
    categories=["未启用 ObsView", "启用 ObsView"],
    series=[{"name": "总 Token", "values": [62898, 22798]}],
    y_title="总 Token",
    y_unit="",
    source="来源：02_实验数据/对照汇总.csv（35 题配对）",
    show_values=True,
    palette="sci_bluegreen",
    font_family=FONT,
)

p8 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("结果一：准确率持平，Token 下降 63.75%", "RESULTS · 总体对照", 8)}
    {chart8}
    <shape type="text" topLeftX="580" topLeftY="170" width="316" height="36">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>诊断得分</p></content>
    </shape>
    <shape type="text" topLeftX="580" topLeftY="210" width="316" height="36">
      <content textType="body" fontSize="26" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>35 / 35　两组相同</p></content>
    </shape>
    <shape type="text" topLeftX="580" topLeftY="266" width="316" height="36">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>总 Token</p></content>
    </shape>
    <shape type="text" topLeftX="580" topLeftY="306" width="316" height="36">
      <content textType="body" fontSize="22" fontFamily="{FONT}" color="{BODY}"><p>62,898 → 22,798</p></content>
    </shape>
    <shape type="text" topLeftX="580" topLeftY="352" width="316" height="36">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>节省 40,100 Token（63.75%）</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="470" width="832" height="24">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>输入 Token 61,694 → 21,594；生成 Token 两组均为 1,204；35 题用量全部下降，逐题节省中位数 843 Token。</p></content>
    </shape>
  </data>
  {note_xml([
    "先看总体结果。两组诊断得分都是 35/35，准确率完全持平。",
    "但总 Token 从 62,898 降到 22,798，省了 40,100，节省率 63.75%。拆分来看，生成 Token 两组都是 1,204，省下来的几乎全部来自输入侧。",
    "而且 35 道题每题用量都下降，逐题节省的中位数是 843 Token。",
  ])}
</slide>"""
pages.append(p8)

# ---------- 第 9 页 证据保留与处理触发 ----------
p9 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("结果二：失败证据 129/129 完整保留", "RESULTS · 证据保留", 9)}
    <shape type="text" topLeftX="64" topLeftY="170" width="250" height="36">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>完整失败证据</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="210" width="250" height="56">
      <content textType="body" fontSize="32" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>129 / 129</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="284" width="250" height="70">
      <content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.7"><p>同一用例的标识、位置、错误首行在模型观测中均可见</p></content>
    </shape>
    <line startX="350" startY="170" endX="350" endY="354"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="390" topLeftY="170" width="220" height="36">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>专项触发</p></content>
    </shape>
    <shape type="text" topLeftX="390" topLeftY="210" width="220" height="48">
      <content textType="body" fontSize="28" fontFamily="{FONT}" color="{INK}" bold="true"><p>32 / 35</p></content>
    </shape>
    <shape type="text" topLeftX="390" topLeftY="270" width="220" height="36">
      <content textType="caption" fontSize="14" fontFamily="{FONT}" color="{BODY}"><p>91.43% 的日志被识别处理</p></content>
    </shape>
    <line startX="650" startY="170" endX="650" endY="354"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="690" topLeftY="170" width="206" height="36">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>生成结构化摘要</p></content>
    </shape>
    <shape type="text" topLeftX="690" topLeftY="210" width="206" height="48">
      <content textType="body" fontSize="28" fontFamily="{FONT}" color="{INK}" bold="true"><p>22 / 35</p></content>
    </shape>
    <shape type="text" topLeftX="690" topLeftY="270" width="206" height="36">
      <content textType="caption" fontSize="14" fontFamily="{FONT}" color="{BODY}"><p>62.86% 产出更短摘要</p></content>
    </shape>
    <line startX="64" startY="386" endX="896" endY="386"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="408" width="832" height="56">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.7"><p>注意：答对两个问题不等于每条错误细节都被保留；本批 35 题中 129 条失败证据经逐条核对全部可见。</p></content>
    </shape>
  </data>
  {note_xml([
    "省 Token 的前提是信息不丢。我们逐条核对失败证据：129 条失败用例的标识、位置和错误首行，在模型观测里都能看到，也就是 129/129 保留。",
    "触发层面，32 份日志被专项识别处理，占 91.43%；其中 22 份真正生成了更短的结构化摘要，占 62.86%。",
    "这里要强调一个口径：两个问题答对，并不自动等于每条错误细节都保留；这一批题目是逐条核对过证据可见性的。",
  ])}
</slide>"""
pages.append(p9)

# ---------- 第 10 页 节省来源分析 ----------
chart10 = chart_slide(
    "grouped_bar", 64, 166, 470, 290,
    categories=["结构化摘要", "短日志原文", "全部通过"],
    series=[
        {"name": "未启用 Token", "values": [55931, 6001, 966]},
        {"name": "启用后 Token", "values": [15883, 5961, 954]},
    ],
    y_title="Token",
    source="来源：01_实验报告/实验报告.md · 用量减少在哪里",
    show_values=True,
    palette="sci_bluegreen",
    font_family=FONT,
)

p10 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("结果三：节省主要来自长日志摘要", "RESULTS · 节省来源", 10)}
    {chart10}
    <shape type="text" topLeftX="580" topLeftY="172" width="316" height="34">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>三类处理方式（共 35 题）</p></content>
    </shape>
    <shape type="text" topLeftX="580" topLeftY="216" width="316" height="70">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.8">
        <ul>
          <li><p>结构化摘要 22 题：节省 40,048 Token</p></li>
          <li><p>短日志原文 10 题：节省 40 Token</p></li>
          <li><p>全部通过 3 题：节省 12 Token</p></li>
        </ul>
      </content>
    </shape>
    <shape type="rect" topLeftX="580" topLeftY="316" width="316" height="86">
      <fill><fillColor color="rgba(81,157,120,0.10)"/></fill>
    </shape>
    <shape type="text" topLeftX="596" topLeftY="332" width="284" height="56">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.7"><p>摘要题贡献 <span color="{GREEN}" bold="true">99.87%</span> 的节省量；短日志与全通过样本基本不压缩，仅存在展示格式差异。</p></content>
    </shape>
  </data>
  {note_xml([
    "再看省下来的 Token 来自哪里。我们按 ObsView 的处理方式把 35 题分成三类。",
    "22 题生成了结构化摘要，从 55,931 降到 15,883，省了 40,048；10 题短日志保留原文，只省 40；3 题全部通过，省 12。",
    "也就是说，99.87% 的节省来自长日志摘要；短日志和全通过样本不强行压缩，这也符合我们“短日志保留原文”的设计。",
  ])}
</slide>"""
pages.append(p10)

# ---------- 第 11 页 典型样例 ----------
p11 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("样例：click/formatting 一题的对照", "RESULTS · 样例", 11)}
    <shape type="text" topLeftX="64" topLeftY="166" width="380" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>题目真值</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="210" width="380" height="100">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>失败用例数：8 个</p></li>
          <li><p>首个失败函数：test_basic_functionality</p></li>
        </ul>
      </content>
    </shape>
    <line startX="496" startY="166" endX="496" endY="330"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="536" topLeftY="166" width="360" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>两组作答与用量</p></content>
    </shape>
    <shape type="text" topLeftX="536" topLeftY="210" width="360" height="36">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>对照组：8 个失败，函数名正确，2,780 Token</p></content>
    </shape>
    <shape type="text" topLeftX="536" topLeftY="256" width="360" height="36">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>实验组：8 个失败，函数名正确，823 Token</p></content>
    </shape>
    <line startX="64" startY="356" endX="896" endY="356"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="380" width="832" height="80">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>单题用量 2,780 → 823 Token，节省 1,957（70.40%）</p></li>
          <li><p>两组给出的失败数与首个失败函数完全一致，观测中 8 条失败证据均保留</p></li>
        </ul>
      </content>
    </shape>
  </data>
  {note_xml([
    "用一道题看具体效果，click/formatting，真值是 8 个失败、首个失败函数 test_basic_functionality。",
    "对照组答对，用了 2,780 Token；实验组同样答对，只用 823 Token，单题省了 70.4%。",
    "这道题说明：摘要整理压缩了篇幅，但失败数和首个失败函数这些关键信息都保留了下来。",
  ])}
</slide>"""
pages.append(p11)

# ---------- 第 12 页 复现核验 ----------
p12 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("独立复现：第二次测量结论一致", "REPRODUCIBILITY", 12)}
    <table topLeftX="64" topLeftY="170" width="832" height="180">
      <colgroup><col width="280"/><col width="276"/><col width="276"/></colgroup>
      <tr height="44">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>测量批次</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>报告数据</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>WSL 从源码复现</p></content></td>
      </tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>诊断得分</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>35 / 35</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>35 / 35</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>总 Token（未启用 → 启用）</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>62,898 → 22,798</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>66,826 → 23,509</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>节省率 / 触发 / 摘要</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>63.75% · 32 · 22</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>64.82% · 30 · 20</p></content></td></tr>
    </table>
    <shape type="text" topLeftX="64" topLeftY="382" width="832" height="80">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>两次测量使用同一 ObsView 实现，仅比较关闭与开启；复现批次完整展示 123/131 条失败证据</p></li>
          <li><p>得分相同不等于所有错误细节都被保留；跨环境的路径、对象地址与硬件结果可能不同</p></li>
        </ul>
      </content>
    </shape>
  </data>
  {note_xml([
    "我们还做了第二次独立复现：在 WSL 上从四份源码重新生成日志并运行两组 Agent。",
    "复现批次同样是 35/35 全对，总 Token 从 66,826 降到 23,509，节省 64.82%，和第一次测量的趋势一致。",
    "需要说明：复现批次完整展示了 123/131 条证据，比第一次略少；两次得分相同不能推断所有错误细节都保留，跨环境的路径和硬件结果也可能不同。",
  ])}
</slide>"""
pages.append(p12)

# ---------- 第 13 页 结论与局限 ----------
p13 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("结论与适用边界", "CONCLUSION", 13)}
    <shape type="text" topLeftX="64" topLeftY="160" width="380" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{GREEN}" bold="true"><p>主要结论</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="200" width="380" height="160">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>在本批日志诊断任务上，ObsView 保持 35/35 诊断准确率，同时降低约 64% 的输入 Token</p></li>
          <li><p>失败证据逐条保留，节省集中来自长日志的结构化摘要</p></li>
        </ul>
      </content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="160" width="400" height="34">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{INK}" bold="true"><p>适用边界与局限</p></content>
    </shape>
    <shape type="text" topLeftX="496" topLeftY="200" width="400" height="160">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>样本也用于工具调试，每题每组仅一次；结论限于“先读完整报告再回答”的流程</p></li>
          <li><p>未验证未见任务表现与代码修复成功率；不同提示下模型可能自行过滤关键内容</p></li>
        </ul>
      </content>
    </shape>
    <line startX="64" startY="392" endX="896" endY="392"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="414" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>后续方向：扩大到更多项目与更长日志、多次重复运行检验稳定性，并观测对修复任务成功率的影响。</p></content>
    </shape>
  </data>
  {note_xml([
    "总结一下结论：在这批日志诊断任务上，ObsView 在保持全部答对的前提下，把输入 Token 降低了约六成四，失败证据逐条保留，节省主要来自长日志摘要。",
    "边界也要讲清楚：这批日志也用于工具调试，每题每组只跑一次，结论只适用于先读完整报告再回答的流程；我们没有验证未见任务和代码修复成功率。",
    "后续可以扩大项目和日志规模、重复运行看稳定性，再进一步观测它对修复任务成功率的影响。",
  ])}
</slide>"""
pages.append(p13)

# ---------- 第 14 页 三人分工 ----------
p14 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("三人分工：四阶段工作量拆分", "TEAM WORK", 14)}
    <table topLeftX="64" topLeftY="158" width="832" height="260">
      <colgroup><col width="150"/><col width="240"/><col width="240"/><col width="202"/></colgroup>
      <tr height="42">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>阶段</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>成员 A</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>成员 B</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>成员 C</p></content></td>
      </tr>
      <tr height="54">
        <td><content textType="body" fontSize="15" bold="true" fontFamily="{FONT}" color="{INK}"><p>① 实验设计</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>确定研究问题、对照变量与判分口径；整理样本清单与真值</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>选定模型、框架与参数；核对 ObsView 处理规则与观测预算</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>梳理被测项目版本与三阶段测试核验流程</p></content></td>
      </tr>
      <tr height="54">
        <td><content textType="body" fontSize="15" bold="true" fontFamily="{FONT}" color="{INK}"><p>② 跑实验</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>准备运行环境、隔离工作区并执行对照组</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>执行实验组运行，保存会话轨迹与工具观测</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>复现核验：源码完整性、日志三阶段与证据一致性核对</p></content></td>
      </tr>
      <tr height="54">
        <td><content textType="body" fontSize="15" bold="true" fontFamily="{FONT}" color="{INK}"><p>③ 分析数据</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>汇总准确率、Token 与节省率，生成对照图表</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>按处理方式分类，定位节省来源并核对失败证据</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>整理典型样例、复现批次对比与局限说明</p></content></td>
      </tr>
      <tr height="54">
        <td><content textType="body" fontSize="15" bold="true" fontFamily="{FONT}" color="{INK}"><p>④ 汇报</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>汇报背景、实验设计与结论页，主讲前半段</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>汇报观测层流程与结果图表，主讲中段</p></content></td>
        <td><content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>汇报复现核验、局限与分工，准备答疑材料</p></content></td>
      </tr>
    </table>
    <shape type="text" topLeftX="64" topLeftY="438" width="832" height="24">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>注：成员 A / B / C 为占位，汇报前替换为实际姓名；各阶段在组内交叉复核。</p></content>
    </shape>
  </data>
  {note_xml([
    "最后是分工。我们把整个实验分成实验设计、跑实验、分析数据、汇报四个阶段，三个人交叉配合。",
    "成员 A 偏设计和对照汇总，成员 B 偏执行运行和节省来源分析，成员 C 偏复现核验、样例整理和答疑准备；汇报时三个人分段主讲。",
    "表里的成员 A/B/C 是占位，正式汇报前换成大家的姓名。",
  ])}
</slide>"""
pages.append(p14)

# ---------- 第 15 页 结束页 ----------
p15 = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    <line startX="64" startY="210" endX="180" endY="210"><border color="{GREEN}" width="3"/></line>
    <shape type="text" topLeftX="64" topLeftY="234" width="832" height="60">
      <content textType="title" fontSize="36" fontFamily="{FONT}" color="{INK}" bold="true"><p>感谢聆听 · 欢迎提问</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="316" width="832" height="36">
      <content textType="body" fontSize="17" fontFamily="{FONT}" color="{BODY}"><p>ObsView：在保留失败信息与诊断准确率的前提下，压缩工具观测的 Token 用量</p></content>
    </shape>
  </data>
  {note_xml([
    "我的汇报到这里，感谢各位老师和同学，欢迎提问。",
    "如果老师问到具体口径，我们准备了备答材料，包括样本划分、Token 统计方式和证据核对标准。",
  ])}
</slide>"""
pages.append(p15)

print("total pages:", len(pages))

# 保存 XML 以便检查
for i, px in enumerate(pages, 1):
    with open(os.path.join(CWD, f"slide-{i:02d}.xml"), "w", encoding="utf-8") as f:
        f.write(px)

# 逐页写入
for i, px in enumerate(pages, 1):
    res = publish_slide(px, presentation=PRES_ID, cwd=CWD, page=i)
    print(f"page {i}:", res.get("ok") if isinstance(res, dict) else res)


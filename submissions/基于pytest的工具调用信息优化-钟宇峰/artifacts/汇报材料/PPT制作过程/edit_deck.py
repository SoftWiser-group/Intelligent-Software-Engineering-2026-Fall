# -*- coding: utf-8 -*-
"""编辑现有幻灯片：插入新页、整页覆盖、删除脉络页。"""
import sys, os, json

SKILL = r"C:\Users\ASUS\AppData\Local\DoubaoWork\User Data\Default\.doubaowork\agent_mode\workspace\.skills\ppt\scripts"
sys.path.insert(0, SKILL)
from gen_svg_charts import chart_slide
from svg_lib.atomize_svg_to_slide import publish_slide

PRES_ID = "F5VnsfINnlH4qudcgoZc1DSRn0f"
CWD = os.path.dirname(os.path.abspath(__file__))

INK = "rgba(24, 38, 58, 1)"
BODY = "rgba(74, 85, 104, 1)"
GREEN = "rgba(81, 157, 120, 1)"
LINE = "rgba(216, 224, 232, 1)"
BG = "rgba(252, 252, 250, 1)"
FONT = "Microsoft YaHei"

def note_xml(text):
    if not text:
        return ""
    ps = "".join(f"<p>{t}</p>" for t in text)
    return f"<note><content textType=\"body\" fontSize=\"14\" fontFamily=\"{FONT}\" lineSpacing=\"multiple:1.8\">{ps}</content></note>"

def header(title, kicker, page_no):
    return f"""
    <shape type="text" topLeftX="64" topLeftY="44" width="160" height="22">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{GREEN}" letterSpacing="1"><p>{kicker}</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="70" width="760" height="48">
      <content textType="title" fontSize="30" fontFamily="{FONT}" color="{INK}" bold="true"><p>{title}</p></content>
    </shape>
    <line startX="64" startY="126" endX="896" endY="126"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="860" topLeftY="44" width="36" height="22">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="right"><p>{page_no:02d}</p></content>
    </shape>"""

# 新页 A：Agent、API 与测试数据来源（插到背景页 phR 之前）
p_agent = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("实验使用的 Agent、API 与数据来源", "SETUP", 3)}
    <shape type="text" topLeftX="64" topLeftY="156" width="380" height="30">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>智能体与模型</p></content>
    </shape>
    <shape type="text" topLeftX="64" topLeftY="196" width="380" height="150">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>智能体框架：mini-SWE-agent 2.4.6，DefaultAgent</p></li>
          <li><p>推理模型：本地 Qwen2.5-Coder 3B（Q4_K_M 量化）</p></li>
          <li><p>推理通道：Ollama 本地接口，不调用付费云端 API</p></li>
        </ul>
      </content>
    </shape>
    <line startX="480" startY="156" endX="480" endY="346"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="516" topLeftY="156" width="380" height="30">
      <content textType="body" fontSize="16" fontFamily="{FONT}" color="{INK}" bold="true"><p>测试数据来源</p></content>
    </shape>
    <shape type="text" topLeftX="516" topLeftY="196" width="380" height="150">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.9">
        <ul>
          <li><p>被测源码：Click 8.1.7、Pygments 2.17.2、Rich v13.7.0、Werkzeug 3.0.1，合计 3,429 个文件</p></li>
          <li><p>35 份 pytest 日志：在临时副本注入故障后运行真实测试得到</p></li>
          <li><p>真值来自归档的 pytest 独立测试事件，不使用模型自报</p></li>
        </ul>
      </content>
    </shape>
    <line startX="64" startY="376" endX="896" endY="376"><border color="{LINE}" width="1"/></line>
    <shape type="text" topLeftX="64" topLeftY="398" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>故障经原始 / 注入 / 恢复三阶段测试核验：改动前全通过、注入后出现对应失败、恢复后回到通过。</p></content>
    </shape>
  </data>
  {note_xml([
    "先交代实验用的工具和数据。智能体框架是 mini-SWE-agent 2.4.6，推理模型是本地的 Qwen2.5-Coder 3B，通过 Ollama 本地接口调用，没有走付费云端 API。",
    "测试数据来自四个真实开源项目：Click、Pygments、Rich、Werkzeug，共 3,429 个源码文件；35 份 pytest 日志是在临时副本上注入故障后跑真实测试生成的。",
    "判分真值用归档的 pytest 独立测试事件，不用模型自己报的结果；每个故障都经过原始、注入、恢复三个阶段核验。",
  ])}
</slide>"""

# 覆盖：原参数页 php → 模型与运行参数（归入实验设计）
p_param = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("实验设计：固定模型与运行参数", "DESIGN · 3/3", 6)}
    <table topLeftX="64" topLeftY="170" width="832" height="220">
      <colgroup><col width="260"/><col width="572"/></colgroup>
      <tr height="44">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>项目</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content textType="body" fontSize="15" bold="true" color="rgba(255,255,255,1)" fontFamily="{FONT}"><p>取值</p></content></td>
      </tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>模型 / 框架</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>Qwen2.5-Coder 3B（Q4_K_M）＋ mini-SWE-agent 2.4.6，DefaultAgent</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>采样参数</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>温度 0，种子 42，上下文窗口 24,576，每次生成上限 256 Token</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>观测预算</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>ObsView 展示预算 1,200 Token；每题每组仅运行一次</p></content></td></tr>
      <tr height="36"><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>执行方式</p></content></td><td><content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}"><p>两组交替先后执行，日志生成命令与模型读取命令分属两个阶段</p></content></td></tr>
    </table>
    <shape type="text" topLeftX="64" topLeftY="418" width="832" height="40">
      <content textType="body" fontSize="15" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>固定温度、种子与生成上限，降低采样波动；唯一变量为观测层是否启用。</p></content>
    </shape>
  </data>
  {note_xml([
    "进入实验设计。为让两组可比，模型和参数全部固定：Qwen2.5-Coder 3B 配 mini-SWE-agent 2.4.6。",
    "温度 0、种子 42，上下文窗口 24,576，每次生成最多 256 Token；ObsView 展示预算 1,200 Token。",
    "每题每组只跑一次，两组交替执行；整个实验唯一变量是观测层是否启用。",
  ])}
</slide>"""

# 覆盖：原节省来源页 phz → 数据分析对照表（含表格）
chart10 = chart_slide(
    "grouped_bar", 64, 166, 400, 250,
    categories=["结构化摘要", "短日志原文", "全部通过"],
    series=[
        {"name": "未启用 Token", "values": [55931, 6001, 966]},
        {"name": "启用后 Token", "values": [15883, 5961, 954]},
    ],
    y_title="Token",
    show_values=True,
    palette="sci_bluegreen",
    font_family=FONT,
)

p_table = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("数据分析：三类样本的 Token 对照", "ANALYSIS · 节省来源", 10)}
    {chart10}
    <table topLeftX="500" topLeftY="170" width="396" height="180">
      <colgroup><col width="156"/><col width="120"/><col width="120"/></colgroup>
      <tr height="40">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content fontSize="13" fontFamily="{FONT}" color="rgba(255,255,255,1)" bold="true" textAlign="center"><p>处理方式</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content fontSize="13" fontFamily="{FONT}" color="rgba(255,255,255,1)" bold="true" textAlign="center"><p>题数</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content fontSize="13" fontFamily="{FONT}" color="rgba(255,255,255,1)" bold="true" textAlign="center"><p>节省 Token</p></content></td>
      </tr>
      <tr height="36"><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>结构化摘要</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="center"><p>22</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{GREEN}" bold="true" textAlign="center"><p>40,048</p></content></td></tr>
      <tr height="36"><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>短日志原文</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="center"><p>10</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="center"><p>40</p></content></td></tr>
      <tr height="36"><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>全部通过</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="center"><p>3</p></content></td><td><content fontSize="13" fontFamily="{FONT}" color="{BODY}" textAlign="center"><p>12</p></content></td></tr>
    </table>
    <shape type="text" topLeftX="500" topLeftY="376" width="396" height="60">
      <content textType="body" fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.7"><p>摘要题贡献 <span color="{GREEN}" bold="true">99.87%</span> 的节省量；短日志与全通过样本基本不压缩，仅存在展示格式差异。</p></content>
    </shape>
  </data>
  {note_xml([
    "数据分析先看节省来自哪里。按 ObsView 处理方式把 35 题分成三类，左边是两组 Token 对照，右边是题数和节省量表格。",
    "22 题生成结构化摘要，节省 40,048 Token；10 题短日志保留原文，省 40；3 题全部通过，省 12。",
    "99.87% 的节省来自长日志摘要；短日志和全通过样本不强行压缩，符合设计预期。",
  ])}
</slide>"""

# 覆盖：分工页 phc（三人新职责）
p_team = f"""<slide>
  <style><fill><fillColor color="{BG}"/></fill></style>
  <data>
    {header("成员分工", "TEAM WORK", 14)}
    <table topLeftX="64" topLeftY="170" width="832" height="220">
      <colgroup><col width="200"/><col width="632"/></colgroup>
      <tr height="44">
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content fontSize="15" fontFamily="{FONT}" color="rgba(255,255,255,1)" bold="true"><p>成员</p></content></td>
        <td><fill><fillColor color="rgba(24,38,58,1)"/></fill><content fontSize="15" fontFamily="{FONT}" color="rgba(255,255,255,1)" bold="true"><p>职责分工</p></content></td>
      </tr>
      <tr height="48">
        <td><content fontSize="15" fontFamily="{FONT}" color="{INK}" bold="true"><p>全体三人</p></content></td>
        <td><content fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>共同确认实验主题、研究问题与整体方案，对齐对照口径与评价标准。</p></content></td>
      </tr>
      <tr height="48">
        <td><content fontSize="15" fontFamily="{FONT}" color="{INK}" bold="true"><p>成员 A</p></content></td>
        <td><content fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>负责寻找合适的智能体框架与测试模型，确定可运行的 Agent、模型版本与推理接口。</p></content></td>
      </tr>
      <tr height="48">
        <td><content fontSize="15" fontFamily="{FONT}" color="{INK}" bold="true"><p>成员 B</p></content></td>
        <td><content fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>负责获取测试数据，调用 API 完成两组测试运行，保存日志、轨迹与工具观测。</p></content></td>
      </tr>
      <tr height="48">
        <td><content fontSize="15" fontFamily="{FONT}" color="{INK}" bold="true"><p>我（成员 C）</p></content></td>
        <td><content fontSize="14" fontFamily="{FONT}" color="{BODY}" lineSpacing="multiple:1.6"><p>负责汇总实验材料与数据，整理对照结果、图表与讲稿，并在课堂上进行汇报。</p></content></td>
      </tr>
    </table>
    <shape type="text" topLeftX="64" topLeftY="410" width="832" height="24">
      <content textType="caption" fontSize="13" fontFamily="{FONT}" color="{BODY}"><p>注：成员 A / B 为占位，汇报前替换为实际姓名；三人在主题确认与材料复核环节交叉配合。</p></content>
    </shape>
  </data>
  {note_xml([
    "分工按三人职责划分。实验主题由三个人共同确认，先把研究问题和整体方案对齐。",
    "成员 A 负责寻找合适的智能体框架和测试模型，确定可运行的 Agent、模型版本和推理接口；成员 B 负责获取测试数据，调用 API 跑两组测试，保存日志和轨迹。",
    "我负责汇总实验材料和数据，整理对照结果、图表和讲稿，并在课堂上汇报。",
  ])}
</slide>"""

# 1) 在背景页 phR 之前插入新页（Agent/API/数据来源）
r1 = publish_slide(p_agent, presentation=PRES_ID, cwd=CWD, before_slide_id="phR")
print("insert agent page:", r1.get("ok") if isinstance(r1, dict) else r1)

# 2) 整页覆盖参数页
r2 = publish_slide(p_param, presentation=PRES_ID, cwd=CWD, slide_id="php")
print("update param page:", r2.get("ok") if isinstance(r2, dict) else r2)

# 3) 整页覆盖节省来源页为对照表
r3 = publish_slide(p_table, presentation=PRES_ID, cwd=CWD, slide_id="phz")
print("update table page:", r3.get("ok") if isinstance(r3, dict) else r3)

# 4) 整页覆盖分工页
r4 = publish_slide(p_team, presentation=PRES_ID, cwd=CWD, slide_id="phc")
print("update team page:", r4.get("ok") if isinstance(r4, dict) else r4)

#!/usr/bin/env python3
"""Generate crisp publication-grade original SVG and @2x PNG architecture diagrams."""

from __future__ import annotations

import asyncio
import json
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "assets" / "original_diagrams"
def _find_chrome() -> str:
    import shutil as _sh
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        _sh.which("google-chrome"),
        _sh.which("chromium"),
        _sh.which("chromium-browser"),
        _sh.which("chrome"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    raise RuntimeError("No Chrome/Chromium binary found in PATH or /Applications")

CHROME_BIN = _find_chrome()

FIG1_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 560" width="1180" height="560" font-family="-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif">
  <defs>
    <marker id="arr-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#475569"/>
    </marker>
    <marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#1c3b42"/>
    </marker>
    <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#b91c1c"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#b45309"/>
    </marker>
  </defs>

  <rect width="1180" height="560" fill="#ffffff"/>
  <text x="28" y="34" font-size="19" font-weight="800" fill="#0f172a">Track 1 Idea 1 受控三组工作流实验架构对比（Spec or Vibe?）</text>
  <text x="28" y="56" font-size="12.5" fill="#475569">三大云端模型（Haiku-5.5 / GPT-6-Luna / GLM-5.3-Flash, T=0.0）× 统一 Haiku Oracle × 外部官方隐藏测试子进程沙箱</text>

  <!-- Arm 1: Vibe Coding -->
  <rect x="28" y="78" width="1124" height="122" rx="12" fill="#fffbeb" stroke="#d97706" stroke-width="1.6"/>
  <rect x="28" y="78" width="215" height="122" rx="12" fill="#b45309"/>
  <rect x="225" y="78" width="18" height="122" fill="#b45309"/>
  <text x="135" y="128" text-anchor="middle" font-size="15.5" font-weight="800" fill="#ffffff">Arm 1 · Vibe Coding</text>
  <text x="135" y="150" text-anchor="middle" font-size="12" fill="#fef3c7">传统单轮盲猜基线</text>
  <text x="135" y="170" text-anchor="middle" font-size="11" fill="#fde68a">模糊需求 → 编码 → 验收</text>

  <rect x="268" y="106" width="220" height="66" rx="8" fill="#ffffff" stroke="#d97706" stroke-width="1.2"/>
  <text x="378" y="133" text-anchor="middle" font-size="13" font-weight="700" fill="#92400e">模糊 / 删减缺口需求</text>
  <text x="378" y="154" text-anchor="middle" font-size="11" fill="#64748b">ClarifyCodeBench / Orchid-BCB</text>

  <line x1="488" y1="139" x2="540" y2="139" stroke="#b45309" stroke-width="2" marker-end="url(#arr-amber)"/>

  <rect x="546" y="106" width="250" height="66" rx="8" fill="#ffffff" stroke="#b45309" stroke-width="1.2"/>
  <text x="671" y="133" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">单轮 Agent 直接猜写实现</text>
  <text x="671" y="154" text-anchor="middle" font-size="11" fill="#b91c1c">风险：把歧义强行坍缩为隐式假设</text>

  <line x1="796" y1="139" x2="848" y2="139" stroke="#b45309" stroke-width="2" marker-end="url(#arr-amber)"/>

  <rect x="854" y="106" width="274" height="66" rx="8" fill="#fef2f2" stroke="#dc2626" stroke-width="1.2"/>
  <text x="991" y="133" text-anchor="middle" font-size="13" font-weight="700" fill="#991b1b">官方隐藏测试集外部评测</text>
  <text x="991" y="154" text-anchor="middle" font-size="11" fill="#7f1d1d">暴露功能覆盖缺失与需求歧义缺陷</text>

  <!-- Arm 2: Spec-Driven Development -->
  <rect x="28" y="218" width="1124" height="190" rx="12" fill="#f0fdf4" stroke="#1c3b42" stroke-width="1.8"/>
  <rect x="28" y="218" width="215" height="190" rx="12" fill="#1c3b42"/>
  <rect x="225" y="218" width="18" height="190" fill="#1c3b42"/>
  <text x="135" y="286" text-anchor="middle" font-size="15.5" font-weight="800" fill="#ffffff">Arm 2 · Spec-Driven</text>
  <text x="135" y="308" text-anchor="middle" font-size="12" fill="#bbf7d0">本文五阶段规约驱动工作流</text>
  <text x="135" y="330" text-anchor="middle" font-size="11" fill="#86efac">澄清 → 规约 → 规划 → 编码 → 验收</text>
  <text x="135" y="352" text-anchor="middle" font-size="10.5" fill="#d1fae5">显式契约 + 自测闭环</text>

  <!-- Top row inside Arm 2: Oracle -->
  <rect x="268" y="232" width="166" height="66" rx="8" fill="#ffffff" stroke="#1c3b42" stroke-width="1.2"/>
  <text x="351" y="257" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1c3b42">1. 需求澄清 Clarify</text>
  <text x="351" y="276" text-anchor="middle" font-size="10.5" fill="#475569">识别未定义术语/边界</text>
  <text x="351" y="290" text-anchor="middle" font-size="10" fill="#059669">计算官方 TKQR / ORA</text>

  <rect x="268" y="328" width="166" height="62" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-dasharray="4 3" stroke-width="1.3"/>
  <text x="351" y="352" text-anchor="middle" font-size="12" font-weight="700" fill="#1e40af">Stakeholder Oracle</text>
  <text x="351" y="370" text-anchor="middle" font-size="10" fill="#334155">只答所问 · 零参考代码泄漏</text>
  <text x="351" y="384" text-anchor="middle" font-size="10" fill="#334155">LLM-Judge 对齐关键问题</text>

  <line x1="336" y1="298" x2="336" y2="324" stroke="#1c3b42" stroke-width="1.6" marker-end="url(#arr-teal)"/>
  <line x1="366" y1="328" x2="366" y2="302" stroke="#2563eb" stroke-width="1.6" marker-end="url(#arr-teal)"/>

  <line x1="434" y1="265" x2="458" y2="265" stroke="#1c3b42" stroke-width="2" marker-end="url(#arr-teal)"/>

  <rect x="464" y="232" width="160" height="66" rx="8" fill="#ffffff" stroke="#1c3b42" stroke-width="1.2"/>
  <text x="544" y="257" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1c3b42">2. 可执行规约 SPEC</text>
  <text x="544" y="276" text-anchor="middle" font-size="10.5" fill="#475569">JSON Schema 自动校验</text>
  <text x="544" y="290" text-anchor="middle" font-size="10" fill="#059669">前置/后置/不变量/异常</text>

  <line x1="624" y1="265" x2="648" y2="265" stroke="#1c3b42" stroke-width="2" marker-end="url(#arr-teal)"/>

  <rect x="654" y="232" width="145" height="66" rx="8" fill="#ffffff" stroke="#1c3b42" stroke-width="1.2"/>
  <text x="726" y="257" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1c3b42">3. 规划 PLAN.md</text>
  <text x="726" y="276" text-anchor="middle" font-size="10.5" fill="#475569">映射每条契约条款</text>
  <text x="726" y="290" text-anchor="middle" font-size="10" fill="#475569">至算法与边界防线</text>

  <line x1="799" y1="265" x2="823" y2="265" stroke="#1c3b42" stroke-width="2" marker-end="url(#arr-teal)"/>

  <rect x="829" y="232" width="145" height="66" rx="8" fill="#ffffff" stroke="#1c3b42" stroke-width="1.2"/>
  <text x="901" y="257" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1c3b42">4. 契约约束编码</text>
  <text x="901" y="276" text-anchor="middle" font-size="10.5" fill="#475569">严格实现 SPEC+PLAN</text>
  <text x="901" y="290" text-anchor="middle" font-size="10" fill="#475569">保留签名与 I/O 协议</text>

  <line x1="974" y1="265" x2="998" y2="265" stroke="#1c3b42" stroke-width="2" marker-end="url(#arr-teal)"/>

  <rect x="1004" y="232" width="130" height="66" rx="8" fill="#ecfdf5" stroke="#059669" stroke-width="1.3"/>
  <text x="1069" y="257" text-anchor="middle" font-size="12.5" font-weight="700" fill="#065f46">5. 盲测验收</text>
  <text x="1069" y="276" text-anchor="middle" font-size="10.5" fill="#047857">基于 SPEC 自写单测</text>
  <text x="1069" y="290" text-anchor="middle" font-size="10" fill="#b91c1c">失败触发有界修复</text>

  <!-- Bounded repair feedback loop + final evaluation note -->
  <path d="M 1069 298 L 1069 360 L 901 360 L 901 304" fill="none" stroke="#b91c1c" stroke-width="1.6" stroke-dasharray="5 3" marker-end="url(#arr-red)"/>
  <rect x="928" y="346" width="118" height="24" rx="5" fill="#fef2f2" stroke="#fca5a5"/>
  <text x="987" y="362" text-anchor="middle" font-size="10.5" font-weight="700" fill="#991b1b">实机自测失败 → 有界修复</text>

  <line x1="1004" y1="298" x2="844" y2="352" stroke="#1c3b42" stroke-width="1.6" marker-end="url(#arr-teal)"/>
  <rect x="464" y="330" width="380" height="58" rx="8" fill="#1c3b42"/>
  <text x="654" y="355" text-anchor="middle" font-size="12.5" font-weight="700" fill="#ffffff">独立外部官方测试集终局评分（临时目录子进程）</text>
  <text x="654" y="375" text-anchor="middle" font-size="10.5" fill="#cbd5e1">Clarify+LCB 官方用例（含浮点容差）+ Orchid-BCB unittest</text>

  <!-- Arm 3: Oracle Clear Spec -->
  <rect x="28" y="426" width="1124" height="108" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="1.6"/>
  <rect x="28" y="426" width="215" height="108" rx="12" fill="#1d4ed8"/>
  <rect x="225" y="426" width="18" height="108" fill="#1d4ed8"/>
  <text x="135" y="468" text-anchor="middle" font-size="15.5" font-weight="800" fill="#ffffff">Arm 3 · Clear Oracle</text>
  <text x="135" y="490" text-anchor="middle" font-size="12" fill="#dbeafe">清晰规约理论上界对照组</text>
  <text x="135" y="510" text-anchor="middle" font-size="11" fill="#bfdbfe">原始无歧义需求 → 编码</text>

  <rect x="268" y="448" width="240" height="64" rx="8" fill="#ffffff" stroke="#2563eb" stroke-width="1.2"/>
  <text x="388" y="475" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1e40af">完整清晰原始规范</text>
  <text x="388" y="495" text-anchor="middle" font-size="10.5" fill="#475569">未删除约束 / 无词汇句法歧义</text>

  <line x1="508" y1="480" x2="554" y2="480" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-gray)"/>

  <rect x="560" y="448" width="236" height="64" rx="8" fill="#ffffff" stroke="#2563eb" stroke-width="1.2"/>
  <text x="678" y="475" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0f172a">同模型单轮实现</text>
  <text x="678" y="495" text-anchor="middle" font-size="10.5" fill="#475569">定位“模型自身编程上限”基准</text>

  <line x1="796" y1="480" x2="848" y2="480" stroke="#2563eb" stroke-width="2" marker-end="url(#arr-gray)"/>

  <rect x="854" y="448" width="274" height="64" rx="8" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.2"/>
  <text x="991" y="473" text-anchor="middle" font-size="12.5" font-weight="700" fill="#1e3a8a">配对计算“纯歧义引发缺陷”</text>
  <text x="991" y="494" text-anchor="middle" font-size="10.5" fill="#334155">Clear PASS 且 Vibe FAIL = 歧义退化任务</text>
</svg>
"""

FIG2_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 470" width="1160" height="470" font-family="-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#334155"/>
    </marker>
    <marker id="arrow-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#059669"/>
    </marker>
    <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L9,5 L0,9 z" fill="#dc2626"/>
    </marker>
  </defs>
  <rect width="1160" height="470" fill="#ffffff"/>
  <text x="28" y="34" font-size="18.5" font-weight="800" fill="#0f172a">理论机理：为何 Vibe Coding 在未充分规约场景失真？规约驱动如何阻断失效链？</text>
  <text x="28" y="56" font-size="12.5" fill="#475569">从规约与正确性关系出发：Correctness(P) 要求实现同时满足显式规约（Specification）与真实用户意图</text>

  <!-- Left Problem Node -->
  <rect x="30" y="135" width="230" height="215" rx="12" fill="#f8fafc" stroke="#334155" stroke-width="1.6"/>
  <rect x="30" y="135" width="230" height="42" rx="12" fill="#1e293b"/>
  <rect x="30" y="165" width="230" height="12" fill="#1e293b"/>
  <text x="145" y="161" text-anchor="middle" font-size="13.5" font-weight="700" fill="#ffffff">现实输入：欠规约自然语言需求</text>
  <text x="46" y="202" font-size="12" font-weight="700" fill="#0f172a">1. 未定义术语 (Terminology)</text>
  <text x="46" y="220" font-size="11" fill="#475569">例：“fine triplet” 具体算术条件缺失</text>
  <text x="46" y="248" font-size="12" font-weight="700" fill="#0f172a">2. 规则与边界缺失 (Edge/Rule)</text>
  <text x="46" y="266" font-size="11" fill="#475569">例：第 K 大 vs 第 K 小、是否取模</text>
  <text x="46" y="294" font-size="12" font-weight="700" fill="#0f172a">3. 词汇/语义软歧义 (Soft)</text>
  <text x="46" y="312" font-size="11" fill="#475569">例：保留函数签名但措辞含糊（Orchid-BCB）</text>

  <!-- Top Path: Vibe Coding Failure -->
  <path d="M 260 190 C 300 190, 300 135, 340 135" fill="none" stroke="#dc2626" stroke-width="2" marker-end="url(#arrow-red)"/>
  <rect x="346" y="82" width="350" height="128" rx="12" fill="#fef2f2" stroke="#dc2626" stroke-width="1.6"/>
  <text x="521" y="108" text-anchor="middle" font-size="14" font-weight="800" fill="#991b1b">Vibe Coding 失败路径：强行确定性猜测</text>
  <text x="364" y="132" font-size="11.5" fill="#1e293b">• 代码生成模型被迫输出单一确定分支，零反问机制</text>
  <text x="364" y="153" font-size="11.5" fill="#1e293b">• 依靠预训练先验猜测最常见语义（高自信误猜）</text>
  <text x="364" y="174" font-size="11.5" fill="#1e293b">• 将“自身猜想”而非“真实需求”当作正确性标准</text>
  <text x="364" y="195" font-size="11" font-weight="700" fill="#b91c1c">→ 结果：即使代码可运行，也与隐含验收规约完全背离</text>

  <line x1="696" y1="146" x2="758" y2="146" stroke="#dc2626" stroke-width="2" marker-end="url(#arrow-red)"/>
  <rect x="764" y="96" width="366" height="104" rx="12" fill="#fff1f2" stroke="#b91c1c" stroke-width="1.6"/>
  <text x="947" y="124" text-anchor="middle" font-size="13.5" font-weight="800" fill="#991b1b">歧义退化与盲区后果</text>
  <text x="782" y="149" font-size="11.5" fill="#334155">1. WrongAnswer (静默语义错位，无编译报错)</text>
  <text x="782" y="170" font-size="11.5" fill="#334155">2. 人工验收发现返工，但已丢失上下文对齐成本</text>

  <!-- Bottom Path: Spec-Driven Stabilization -->
  <path d="M 260 295 C 300 295, 300 328, 340 328" fill="none" stroke="#059669" stroke-width="2" marker-end="url(#arrow-green)"/>
  <rect x="346" y="238" width="350" height="198" rx="12" fill="#ecfdf5" stroke="#059669" stroke-width="1.8"/>
  <text x="521" y="264" text-anchor="middle" font-size="14" font-weight="800" fill="#065f46">Spec-Driven 阻断路径：主动澄清 × 契约锚定</text>
  <text x="364" y="288" font-size="11.5" font-weight="700" fill="#0f172a">① 澄清减熵 (Clarification Elicitation)</text>
  <text x="376" y="307" font-size="11" fill="#334155">主动识别未定义约束并向 Oracle 精准提问（不瞎猜）</text>
  <text x="364" y="331" font-size="11.5" font-weight="700" fill="#0f172a">② 显式可执行规约 (Executable SPEC.json)</text>
  <text x="376" y="350" font-size="11" fill="#334155">将后置条件/不变量/边界写死，供下游编码与测试共用</text>
  <text x="364" y="374" font-size="11.5" font-weight="700" fill="#0f172a">③ 基于规约的自我验收 (Spec-Derived Tests)</text>
  <text x="376" y="393" font-size="11" fill="#334155">真机子进程实跑验收用例，先于人类拦截实现背离</text>
  <text x="364" y="418" font-size="11" font-weight="700" fill="#047857">⚠ 代价边界：多阶段对话增加 Token/延迟；若强行</text>
  <text x="376" y="431" font-size="10.5" fill="#92400e">脑补过度约束（Over-specification）也可能反伤泛化</text>

  <line x1="696" y1="337" x2="758" y2="337" stroke="#059669" stroke-width="2" marker-end="url(#arrow-green)"/>
  <rect x="764" y="265" width="366" height="142" rx="12" fill="#1c3b42"/>
  <text x="947" y="294" text-anchor="middle" font-size="13.5" font-weight="800" fill="#ffffff">Spec-Driven 收益与工程适用判据</text>
  <text x="782" y="320" font-size="11.5" fill="#d1fae5">✓ 高缺失/关键约束盲区：澄清+契约显著缩小与 Clear 差距</text>
  <text x="782" y="344" font-size="11.5" fill="#d1fae5">✓ 需警惕自测与外评背离及非必要修改风险</text>
  <text x="782" y="368" font-size="11.5" fill="#fde68a">△ 签名清晰的软歧义：Spec 覆盖率下降，宜谨慎启用</text>
  <text x="782" y="392" font-size="11" fill="#93c5fd">→ 关键科学问题：各阶段（澄清/契约/自测）各自贡献几何？</text>
</svg>
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def render_svg_to_png(svg_path: Path, png_path: Path, width: int, height: int) -> None:
    import websockets

    html_doc = (
        f"<!doctype html><html><body style='margin:0;background:#fff;'>"
        f"<img src='{svg_path.as_uri()}' style='display:block;width:{width}px;height:{height}px;'/>"
        f"</body></html>"
    )
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        html_file = td_path / "render.html"
        html_file.write_text(html_doc, encoding="utf-8")
        port = _free_port()
        proc = subprocess.Popen(
            [
                CHROME_BIN,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--remote-debugging-port={port}",
                f"--user-data-dir={td_path / 'prof'}",
                f"--window-size={width},{height}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws_url = None
        for _ in range(50):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                    targets = json.loads(r.read().decode("utf-8"))
                ws_url = next(t["webSocketDebuggerUrl"] for t in targets if t.get("type") == "page")
                break
            except Exception:
                await asyncio.sleep(0.15)
        if not ws_url:
            proc.kill()
            raise RuntimeError("Chrome CDP unavailable")

        async with websockets.connect(ws_url, max_size=None) as ws:
            msg_id = 0

            async def send(m: str, p: dict | None = None):
                nonlocal msg_id
                msg_id += 1
                await ws.send(json.dumps({"id": msg_id, "method": m, "params": p or {}}))
                while True:
                    res = json.loads(await ws.recv())
                    if res.get("id") == msg_id:
                        return res.get("result", {})

            await send("Page.enable")
            await send(
                "Emulation.setDeviceMetricsOverride",
                {"width": width, "height": height, "deviceScaleFactor": 2, "mobile": False},
            )
            await send("Page.navigate", {"url": html_file.as_uri()})
            await asyncio.sleep(0.6)
            shot = await send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            import base64

            png_path.write_bytes(base64.b64decode(shot["data"]))
        proc.terminate()
        proc.wait(timeout=3)


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("fig1_spec_vs_vibe_workflow", FIG1_SVG, 1180, 560),
        ("fig2_ambiguity_defect_mechanism", FIG2_SVG, 1160, 470),
    ]
    for name, content, w, h in specs:
        svg_p = OUT_DIR / f"{name}.svg"
        png_p = OUT_DIR / f"{name}.png"
        svg_p.write_text(content, encoding="utf-8")
        await render_svg_to_png(svg_p, png_p, w, h)
        print(f"Generated {png_p.name}")


if __name__ == "__main__":
    asyncio.run(main())

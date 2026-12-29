"""Build the two-arm report and an offline, side-by-side trajectory reader."""
from collections import Counter, defaultdict
from html import escape as esc
from statistics import median
from verify_diagnosis import ROOT, ARMS, LABELS, audit, export, summary

REPORTS = ROOT.parent / "01_实验报告"


def branch(s):
    if s['compressed']:
        return '结构化摘要'
    if s['routed']:
        return '短日志原文'
    return '全部通过'


def fraction(value, n):
    return f"{value}/{n}（{value/n:.2%}）"


pairs = audit()
export(pairs, ROOT)
base, enabled = summary(pairs)
n = len(pairs)
saved = base['total'] - enabled['total']
rate = saved/base['total']
groups = defaultdict(Counter)
diffs = []
for pair in pairs:
    x,y = [pair[k]['score'] for k in ARMS]
    diffs.append(x['total']-y['total'])
    groups[branch(y)].update(n=1, raw=x['total'], indexed=y['total'], saved=diffs[-1])
assert n==35 and base['passed']==enabled['passed']==n and min(diffs)>0
assert sum(v['saved'] for v in groups.values())==saved
assert len({p[a]['score']['command'] for p in pairs for a in ARMS})==1
assert enabled['events']==enabled['retained']
groups_order = ['结构化摘要','短日志原文','全部通过']
big = groups['结构化摘要']['saved']
rows = '\n'.join(f"| {label} | {g['n']} | {g['raw']:,} | {g['indexed']:,} | {g['saved']:,} |"
                 for label in groups_order for g in [groups[label]])
command = pairs[0]['raw']['score']['command']
model = pairs[0]['raw']['doc']
params = model['options']
limits = ('这 35 份日志也用于工具调试，每题每组仅运行一次。两组结果来自配对的本地运行。'
          '结论适用于先读取完整报告、再回答问题的流程。不同提示下，模型也可能自行过滤掉关键内容。'
          '本实验没有验证未见任务的表现或代码修复成功率。')
intro = (f"两组都答对了 **{n}/{n}** 题。启用 ObsView 后，总用量从 **{base['total']:,}** 降到 **{enabled['total']:,}** Token，"
         f"节省 **{saved:,}（{rate:.2%}）**。每题用量均下降，节省量中位数为 {median(diffs):,} Token。")
report = f"""# 工具调用的信息优化

## 实验目的

当智能体读取 pytest 测试日志时，ObsView 能否在保留失败信息和诊断准确率的同时，降低本地模型的 Token 用量？

{intro}

[查看每题的命令、日志与答案](逐题核对.html) · [两组汇总](../02_实验数据/对照汇总.csv) · [逐题配对数据](../02_实验数据/对照逐题.csv)

## 处理方法

智能体先执行 Shell 命令，ObsView 再分析工具返回。文件读取成功和测试通过是两个不同的结果。即使读取命令返回 0，日志仍可能包含失败用例。ObsView 核查报告边界、失败数量和用例明细，对长日志依照原顺序生成函数索引和异常摘要，对短日志保留原文。模型只接收工具观测，独立测试事件仅用于判分。

## 两组结果

| 指标 | 未启用 ObsView | 启用 ObsView |
|---|---:|---:|
| 同时答对失败数和首个失败函数名 | {base['passed']}/{n} | {enabled['passed']}/{n} |
| 触发处理 | — | {fraction(enabled['routed'],n)} |
| 生成更短的结构化摘要 | — | {fraction(enabled['compressed'],n)} |
| 输入 Token | {base['prompt']:,} | {enabled['prompt']:,} |
| 生成 Token | {base['generated']:,} | {enabled['generated']:,} |
| 总 Token | {base['total']:,} | {enabled['total']:,} |

未启用时，模型收到带返回码的完整 Shell 输出。启用后，ObsView 从相同的原始返回中核对失败数、用例标识、位置和异常。多条失败记录按原顺序列出函数名，保留完整测试标识。逐条核对后，ObsView 保留了 **{enabled['retained']}/{enabled['events']} 条失败证据**。

## 用量减少在哪里

按 ObsView 的处理方式给同一批配对任务分类。识别到短日志后直接展示也算触发，只有生成更短的摘要才算压缩。

| 处理方式 | 题数 | 未启用时的总 Token | 启用后的总 Token | 节省 Token |
|---|---:|---:|---:|---:|
{rows}

生成摘要的 {enabled['compressed']} 题贡献了 {big:,} 个 Token 的节省，占总节省量的 {big/saved:.2%}。其余 {n-enabled['compressed']} 题合计节省 {saved-big} 个，包含展示格式差异。

## 样例

以 <code>click/formatting</code> 为例。两组模型均报告 8 个失败用例，并正确给出首个失败函数 <code>test_basic_functionality</code>。启用 ObsView 后，单题总用量由 2,780 降至 823 Token。可在[逐题核对页](逐题核对.html#task-1)展开该任务，查看两组收到的文本。

## 实验条件

- 使用测试集的全部 {n} 份 pytest 日志，涵盖 Click、Werkzeug、Pygments 和 Rich。{enabled['routed']} 份有失败，{n-enabled['routed']} 份全部通过。每组都保留了所有样本。
- 使用本地 Qwen2.5-Coder 3B（Q4_K_M）和 mini-SWE-agent {model['info']['mini_version']}，温度 {params['temperature']}，种子 {params['seed']}，上下文窗口 {params['num_ctx']:,}，每次生成上限 {params['num_predict']}。ObsView 展示预算为 1,200 Token。
- 第一步提示为 <code>Read /repo/build.log.</code>，未指定命令。两组模型都选择了 <code>{command}</code>。同题的原始返回逐字相同。第二步才要求模型报告失败数和首个失败测试的函数名，不带类名和参数。全通过时答案为 0 和 none。
- 用归档测试事件独立判分。两项均正确且未改动报告才算通过。输入和生成用量分别累加两次请求中 Ollama 记录的 prompt_eval_count 和 eval_count。展示预算使用的分词器不参与总用量计算。

{limits}

[复现说明](../04_复现与核验/复现说明.md) · [模型信息](../02_实验数据/model.json) · [核验记录](../04_复现与核验/数据核验.txt)
"""
(REPORTS/'实验报告.md').write_text(report, encoding='utf-8')

css = """
:root{color-scheme:light;--bg:#f5f6f1;--ink:#1b3035;--muted:#52676a;--border:#d6dfd9;--accent:#066553;--paper:#fff;--teal:#087961}
*{box-sizing:border-box} body{margin:0;font:16px/1.6 system-ui,"Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:1144px;margin:auto;padding:34px 26px 80px}a{color:var(--accent);text-underline-offset:3px}
header{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:.87rem;border-bottom:1px solid var(--border);padding-bottom:16px}
header strong{letter-spacing:.05em}h1,h2,h3,p,dl,dd{margin:0}h1{font-size:clamp(1.8rem,4vw,3rem);line-height:1.27;letter-spacing:-.035em;margin:32px 0 12px}
h1 b{color:var(--accent)}h2{font-size:1.35rem;margin:32px 0 6px}h3{font-size:1rem;margin-bottom:6px}p{color:var(--muted)}.mono,pre,code{font-family:ui-monospace,Consolas,monospace}
.panel{margin:24px 0 12px;background:var(--paper);border:1px solid var(--border);border-radius:12px;overflow:hidden}
.panel>div{display:grid;grid-template-columns:144px 1fr 105px 90px 94px 84px;gap:13px;align-items:center;text-align:right;padding:15px 20px;font-variant-numeric:tabular-nums}
.panel>div>span:first-child{text-align:left}.panel .labels{font-size:.82rem;color:var(--muted);border-bottom:1px solid var(--border);background:#f8fbf9;padding-block:10px}
.track{display:block;height:16px;background:#edf1ef;border-radius:3px;overflow:hidden}.track i{display:block;height:100%;background:#788b95}
.enabled{color:var(--accent);font-weight:650}.enabled .track i{background:var(--teal)}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0}
.metrics div{padding:14px 18px;border-radius:8px;border:1px solid var(--border);background:var(--paper)}
.metrics dt{font-size:.9rem;color:var(--muted)}.metrics dd{font-size:1.65rem;font-weight:650;line-height:1.4;color:var(--accent)}
.note{font-size:.9rem}.cases{margin-top:18px}details{background:var(--paper);border-radius:8px;margin:7px 0;border:1px solid var(--border)}
summary{cursor:pointer;padding:14px 18px}details:target{outline:2px solid var(--teal)}summary:hover,summary:focus-visible{background:#edf5ef}summary:focus-visible{outline:2px solid var(--teal)}
.line{display:inline-flex;width:calc(100% - 25px);gap:12px;flex-wrap:wrap;align-items:center;vertical-align:middle;font-variant-numeric:tabular-nums}
.line strong{flex:1;min-width:min(100%,270px);overflow-wrap:anywhere}.flag{font-size:.82rem;color:var(--muted);border-radius:4px;background:#eff3f0;padding:2px 8px}
.line b{color:var(--accent);min-width:125px;text-align:right}article{padding:16px 18px;border-top:1px solid var(--border)}
article p{overflow-wrap:anywhere;line-height:1.8}section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:14px 0 0}
section>div{min-width:0;padding:12px 14px;background:#f5f7f6;border-radius:7px}section>div+div{background:#ebf5f0}section p{font-size:.88rem}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:430px;overflow:auto;font-size:.83rem;margin:10px 0 0;padding:12px;border-radius:5px;line-height:1.54;background:#fff}
nav{display:flex;gap:12px;flex-wrap:wrap;font-size:.9rem;margin:12px 0}footer{margin-top:28px;padding-top:18px;border-top:1px solid var(--border);font-size:.89rem}
@media(max-width:760px){main{padding:16px 12px 40px}.panel>div{grid-template-columns:104px 1fr 72px 52px;gap:7px;padding:11px;font-size:.88rem}
.panel>div>span:nth-child(4),.panel>div>span:nth-child(5){display:none}.metrics{gap:5px}.metrics div{padding:9px}.metrics dd{font-size:1.1rem}.metrics dt{font-size:.76rem}
section{grid-template-columns:1fr}.line{gap:6px;font-size:.86rem}.line strong{min-width:100%}.line b{min-width:0;text-align:left}
article,summary{padding:10px}pre{max-height:245px}section>div{padding:9px}}
@media print{main{padding:0}header nav,.cases,nav,footer a,h2#questions,.hint{display:none}.panel,.metrics div,.track,.track i{print-color-adjust:exact}h1{font-size:24pt}body{background:white}}
"""
html = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>ObsView · 35 份日志的配对对照</title><style>{css}</style></head>
<body><main><header id="top"><strong>ObsView　/　日志诊断实验</strong><span>本地 Qwen2.5-Coder 3B　·　mini-SWE-agent {model['info']['mini_version']}</span></header>
<h1>两组均答对 {n} 题，启用后少用 <b>{rate:.2%}</b> Token</h1>
<p>同样的 {n} 份 pytest 日志，逐题比较失败数和首个失败函数名。用量包括生成读取命令及回答问题时的两次请求。</p>
<div class="panel"><div class="labels"><span>方案</span><span>总用量对比</span><span>总 Token</span><span>输入</span><span>生成</span><span>答对</span></div>"""]
for row in (base,enabled):
    html.append(f"""<div class="{'enabled' if row==enabled else 'off'}"><span>{LABELS[row['arm']]}</span><span class="track"><i style="width:{row['total']/base['total']:.4%}"></i></span><span>{row['total']:,}</span><span>{row['prompt']:,}</span><span>{row['generated']:,}</span><span>{row['passed']}/{n}</span></div>""")
html.append(f"""</div><p class="note">共节省 {saved:,} 个 Token。{n} 题的用量均下降，中位数为每题节省 {median(diffs):,} 个 Token。</p>
<dl class="metrics"><div><dt>触发处理</dt><dd>{enabled['routed']} / {n}</dd></div><div><dt>生成摘要</dt><dd>{enabled['compressed']} / {n}</dd></div><div><dt>保留失败证据</dt><dd>{enabled['retained']} / {enabled['events']}</dd></div></dl>
<p>工具识别到 {enabled['routed']} 份失败报告，其中 {enabled['compressed']} 份生成摘要，{groups['短日志原文']['n']} 份较短，保留原文。另有 {groups['全部通过']['n']} 份全部通过。生成摘要的任务贡献了 {big/saved:.2%} 的节省量。</p>
<h2>测试流程与适用范围</h2><p>只告知模型读取 <code>/repo/build.log</code>，两组都自主选择 <code>{esc(command)}</code>。收到日志后才提出诊断问题。两项均正确才算通过。{esc(limits)}</p>
<nav><a href="实验报告.pdf">PDF 报告</a><a href="../02_实验数据/对照汇总.csv">汇总 CSV</a><a href="../02_实验数据/对照逐题.csv">逐题 CSV</a></nav>
<h2 id="questions">逐题核对</h2><p class="hint">点击任务展开。每行数字依次为未启用和启用 ObsView 时的总 Token。日志、答案和命令均按原文展示。</p><div class="cases">""")
for idx,p in enumerate(pairs,1):
    x,y = [p[k]['score'] for k in ARMS]
    truth = p['truth']
    html.append(f"""<details id="task-{idx}"><summary><span class="line"><strong>{idx:02d}　{esc(p['task'])}</strong><span class="flag">{branch(y)}</span><span>{x['total']:,} → {y['total']:,}</span><b>节省 {x['total']-y['total']:,}</b></span></summary><article>
<p>独立真值　失败 {truth['failed']} 项　·　首个失败函数 <code>{esc(truth['first_test'])}</code></p>
<p>两组命令　<code>{esc(x['command'])}</code>　·　原始返回完全一致</p><section>""")
    for arm in ARMS:
        r = p[arm]
        s = r['score']
        ms = r['doc']['messages']
        html.append(f"""<div><h3>{LABELS[arm]}　·　{'正确' if s['passed'] else '错误'}</h3>
<p>输入 {s['prompt']:,}　生成 {s['generated']:,}　<a href="../02_实验数据/{esc(r['path'])}">查看原始轨迹</a></p>
<pre>{esc(ms[5]['content'])}</pre><p>模型收到的工具返回</p><pre tabindex="0">{esc(ms[3]['content'])}</pre></div>""")
    html.append('</section></article></details>')
html.append('</div><footer>用量由 Ollama 记录。完整轨迹中的 shell_result 保存命令原文输出，messages 保存模型对话。　<a href="#top">返回顶部</a></footer></main></body></html>')
(REPORTS/'逐题核对.html').write_text(''.join(html), encoding='utf-8')

"""Trace Explorer（开发文档 §9）：自包含、只读的原始数据浏览页面。

与报告 HTML 同风格：内联 CSS + 原生 JS，无外部依赖。八类记录（projects / runs /
nodes / symbols / events / changes / mappings / risks）以 JSON 内嵌，前端做标签切换、
关键词过滤、分页、单条 JSON 详情与 hash 深链（证据跳转：报告中的
``trace.html#changes/<id>`` / ``trace.html#risks/<id>`` 直接锚定到对应记录）。

设计取舍：Trace Explorer 是**离线自包含 HTML**（配合报告一起落盘），而非 §10.2 的
HTTP API——保持核心运行时仅依赖 pydantic，HTTP 服务留待后续 Tauri 集成迭代。
"""

from __future__ import annotations

import html as _html
import json

from ies.l2 import L2Repository
from tr.l3.reader.trace_reader import TABLES, TraceReader


def _esc(value) -> str:
    return _html.escape(str(value), quote=True)


_JS = """\
const DATA = __DATA__;
const TABS = __TABS__;
const PAGE_SIZE = 20;
let cur = 'events', keyword = '', page = 1;

function esc(s) {
  return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}
function rows() {
  let list = DATA[cur] || [];
  const kw = keyword.trim().toLowerCase();
  if (kw) list = list.filter(r => JSON.stringify(r).toLowerCase().indexOf(kw) !== -1);
  return list;
}
function title(r) {
  if (cur === 'projects') return r.name || r.project_id;
  if (cur === 'runs') return (r.agent_name || '') + ' · ' + (r.status || r.run_id);
  if (cur === 'nodes') return (r.relative_path || r.name || r.node_id) + (r.node_type ? ' · ' + r.node_type : '');
  if (cur === 'symbols') return (r.qualified_name || r.name || r.symbol_id) + (r.symbol_type ? ' · ' + r.symbol_type : '');
  if (cur === 'events') return r.event_type || r.event_id;
  if (cur === 'changes') return (r.change_type || '') + ' · ' + (r.node_id || r.change_id);
  if (cur === 'mappings') return (r.mapping_type || '') + ' → ' + (r.target_symbol_id || r.target_node_id || r.mapping_id);
  return r.title || r.risk_id;
}
function sub(r) {
  if (cur === 'projects') return 'snapshot=' + (r.current_snapshot_id || '—');
  if (cur === 'runs') return (r.started_at || '') + (r.ended_at ? ' → ' + r.ended_at : '');
  if (cur === 'nodes') return (r.language || '') + ' · ' + (r.parser_status || '');
  if (cur === 'symbols') return 'L' + (r.start_line || 0) + '-' + (r.end_line || 0);
  if (cur === 'events') return (r.target_path || r.command || '') + (r.source_channel ? ' · ' + r.source_channel : '');
  if (cur === 'changes') return '+' + (r.lines_added || 0) + '/-' + (r.lines_deleted || 0);
  if (cur === 'mappings') return (r.mapping_status || '') + ' · conf=' + (r.confidence == null ? '—' : r.confidence);
  return (r.severity || '') + ' · ' + (r.risk_category || '');
}
function render() {
  const list = rows();
  const total = list.length;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if (page > pages) page = pages;
  const start = (page - 1) * PAGE_SIZE;
  const slice = list.slice(start, start + PAGE_SIZE);
  const el = document.getElementById('rows');
  if (!slice.length) {
    el.innerHTML = '<div class="empty">无匹配记录</div>';
  } else {
    el.innerHTML = slice.map(r => {
      const id = r.project_id || r.run_id || r.node_id || r.symbol_id || r.event_id || r.change_id || r.mapping_id || r.risk_id;
      return '<div class="row" id="rec-' + id + '">' +
        '<div class="row-head">' +
          '<span class="row-title">' + esc(title(r)) + '</span>' +
          '<span class="row-sub">' + esc(sub(r)) + '</span>' +
          '<button class="json-btn">JSON</button>' +
        '</div>' +
        '<pre class="json" style="display:none">' + esc(JSON.stringify(r, null, 2)) + '</pre>' +
      '</div>';
    }).join('');
  }
  document.getElementById('pager').textContent = '第 ' + page + ' / ' + pages + ' 页 · 共 ' + total + ' 条';
  document.getElementById('prev').disabled = page <= 1;
  document.getElementById('next').disabled = page >= pages;
  document.querySelectorAll('.json-btn').forEach(b => b.onclick = () => {
    const pre = b.closest('.row').querySelector('.json');
    pre.style.display = pre.style.display === 'none' ? 'block' : 'none';
  });
}
function switchTab(t) {
  cur = t; page = 1;
  document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x.dataset.t === t));
  render();
}
function handleHash() {
  const h = location.hash.slice(1);
  const parts = h.split('/');
  if (TABS.indexOf(parts[0]) !== -1) {
    switchTab(parts[0]);
    if (parts[1]) {
      keyword = parts[1];
      document.getElementById('kw').value = keyword;
      render();
      const target = document.getElementById('rec-' + parts[1]);
      if (target) target.scrollIntoView();
    }
  }
}
document.getElementById('kw').addEventListener('input', e => { keyword = e.target.value; page = 1; render(); });
document.getElementById('prev').addEventListener('click', () => { if (page > 1) { page--; render(); } });
document.getElementById('next').addEventListener('click', () => { page++; render(); });
document.querySelectorAll('.tab').forEach(x => x.addEventListener('click', () => switchTab(x.dataset.t)));
handleHash();
"""


def render_trace_html(
    repo: L2Repository,
    *,
    run_id: str | None = None,
    project_id: str | None = None,
    title: str | None = None,
) -> str:
    """把四类原始记录渲染成自包含 Trace Explorer HTML。"""
    reader = TraceReader(repo)
    data: dict[str, list[dict]] = {}
    for table in TABLES:
        page = reader.query(
            table, run_id=run_id, project_id=project_id,
            page=1, page_size=10_000,
        )
        data[table] = page.items

    data_json = json.dumps(data, ensure_ascii=False)
    js = _JS.replace("__DATA__", data_json).replace("__TABS__", json.dumps(list(TABLES)))

    tabs_html = "".join(
        f'<button class="tab{" active" if i == 0 else ""}" data-t="{t}">{t}</button>'
        for i, t in enumerate(TABLES)
    )
    heading = _esc(title) if title else "Trace Explorer · 只读原始记录"

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{heading}</title>
<style>
  :root {{ --border: #e2e8f0; --muted: #64748b; --bg: #f8fafc; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; margin: 0; background: var(--bg); color: #111827; }}
  .wrap {{ max-width: 960px; margin: 0 auto; padding: 24px 20px 96px; }}
  h1 {{ font-size: 20px; margin: 0 0 4px; }}
  .meta {{ color: var(--muted); font-size: 13px; margin-bottom: 16px; }}
  .tabs {{ display: flex; gap: 6px; margin: 12px 0; flex-wrap: wrap; }}
  .tab {{ border: 1px solid var(--border); background: #fff; border-radius: 999px; padding: 6px 14px; font-size: 13px; cursor: pointer; color: #334155; }}
  .tab.active {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
  .controls {{ display: flex; gap: 10px; align-items: center; margin: 12px 0; }}
  input#kw {{ flex: 1; padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; }}
  .row {{ background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; margin: 8px 0; }}
  .row-head {{ display: flex; align-items: center; gap: 10px; }}
  .row-title {{ font-weight: 600; font-size: 13px; }}
  .row-sub {{ color: var(--muted); font-size: 12px; flex: 1; }}
  .json-btn {{ border: 1px solid var(--border); background: #f8fafc; border-radius: 6px; padding: 3px 10px; font-size: 12px; cursor: pointer; color: #475569; }}
  pre.json {{ margin: 10px 0 0; padding: 12px; background: #0f172a; color: #e2e8f0; font: 12px/1.5 ui-monospace, Consolas, monospace; overflow-x: auto; border-radius: 8px; }}
  .empty {{ color: var(--muted); font-size: 13px; padding: 24px; text-align: center; }}
  .pager {{ display: flex; align-items: center; gap: 10px; margin: 16px 0; font-size: 13px; color: #475569; }}
  .pager button {{ border: 1px solid var(--border); background: #fff; border-radius: 6px; padding: 5px 12px; cursor: pointer; }}
  .pager button:disabled {{ opacity: .4; cursor: default; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{heading}</h1>
  <div class="meta">八类 L2 原始记录 · 只读 · 点击「JSON」展开详情 · hash 深链支持证据跳转（如 #risks/risk-001）</div>
  <div class="tabs">{tabs_html}</div>
  <div class="controls"><input id="kw" placeholder="关键词过滤（匹配记录完整 JSON，大小写不敏感）"></div>
  <div id="rows"></div>
  <div class="pager">
    <button id="prev">上一页</button>
    <span id="pager"></span>
    <button id="next">下一页</button>
  </div>
</div>
<script>
{js}
</script>
</body>
</html>
"""

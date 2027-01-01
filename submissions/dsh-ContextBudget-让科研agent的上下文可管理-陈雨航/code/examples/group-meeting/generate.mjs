// Deterministic teaching fixtures, not measurements from a real system.
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { validateState, plan, project } from '../../src/core.mjs';
import assert from 'node:assert/strict';

const dir = fileURLToPath(new URL('./', import.meta.url));
mkdirSync(join(dir, 'data'), { recursive: true });
const save = (name, text) => writeFileSync(join(dir, name), text, 'utf8');
const constraints = '教学模拟数据，不是真实性能测量。\n问题：开启缓存能否降低检索延迟？\n数据集 toy_queries_v1，20 条请求，单位 ms，预热完成后采样。\np95 使用 nearest-rank：排序后第 ceil(0.95 × N) 个样本。\n只直接比较相同并发设置的实验；不同并发必须分开标注。\n不得把假设写成已验证原因；不得捏造复跑结果。\n组会只需要一张延迟对比图和三条结论，不需要构建完整网站。';
save('data/constraints.txt', constraints);
const runs = [
  { id: 'run_001', cache: false, concurrency: 1, values: [52,54,55,56,57,58,59,60,60,61,62,63,64,65,66,68,70,75,80,82] },
  { id: 'run_002', cache: true, concurrency: 1, values: [20,21,22,23,24,25,26,27,28,29,30,31,32,34,36,38,40,44,48,50] },
  { id: 'run_003', cache: true, concurrency: 4, values: [35,38,40,42,45,48,50,54,58,62,66,70,74,78,84,90,98,104,110,114] },
];
const blocks = [{ id: 'meeting-rules', title: '实验比较与汇报约束', task: 'shared', role: 'user', raw: constraints, protected: true, pinned: true }];
const rows = ['run_id,synthetic,cache,concurrency,requests,cache_hits,p95_ms'];
for (const run of runs) {
  const p95 = [...run.values].sort((a,b) => a-b)[Math.ceil(run.values.length * .95)-1];
  const config = { synthetic: true, run_id: run.id, dataset: 'toy_queries_v1', requests: 20, warmup_complete: true, cache: run.cache, concurrency: run.concurrency, latency_unit: 'ms', percentile_method: 'nearest-rank' };
  const configText = JSON.stringify(config, null, 2);
  const lines = [`SYNTHETIC TEACHING FIXTURE — ${run.id}; not a real benchmark`, `dataset=toy_queries_v1 concurrency=${run.concurrency} cache=${run.cache}`, 'warmup_complete=true latency_unit=ms'];
  run.values.forEach((latency,i) => {
    const hit = run.cache && i < 12;
    lines.push(`request=${String(i+1).padStart(2,'0')} phase=begin query=toy_query_${i+1} dataset=toy_queries_v1`,
      `request=${i+1} phase=cache_lookup hit=${hit} cache_enabled=${run.cache}`,
      `request=${i+1} phase=trace status=ok trace_only=true reason=illustrative_debug_detail_not_additional_timing`,
      `request=${i+1} phase=complete latency_ms=${latency} status=ok`);
  });
  const summary = `SUMMARY run=${run.id} requests=20 cache_hits=${run.cache ? 12 : 0} p95_ms=${p95} concurrency=${run.concurrency}`;
  lines.push(summary, 'INTERPRETATION: Compare only matched configurations. No causal conclusion is encoded in this log.', 'END SYNTHETIC FIXTURE');
  const log = lines.join('\n') + '\n';
  save(`data/${run.id}.config.json`, configText);
  save(`data/${run.id}.log`, log);
  rows.push(`${run.id},true,${run.cache},${run.concurrency},20,${run.cache ? 12 : 0},${p95}`);
  const task = run.id === 'run_003' ? 'anomaly' : 'compare';
  blocks.push({ id: `${run.id}-config`, title: `${run.id} · 实验设置`, task, role: 'tool', raw: configText },
    { id: `${run.id}-log`, title: `${run.id} · 请求明细与汇总`, task, role: 'tool', raw: log });
}
const metrics = rows.join('\n') + '\n';
save('data/metrics.csv', metrics);
blocks.push({ id: 'meeting-metrics', title: '三次实验 · 指标汇总', task: 'shared', role: 'tool', pinned: true, raw: metrics });
const brief = '组会输出：一张图、三条结论。\n图：仅将 run_001 与 run_002 作为同设置对比；run_003 单独标注“并发不同，不能直接比较”。\n已观察：同并发设置下，两份模拟样本的 p95 为 80 ms 与 48 ms。\n尚未验证：run_003 的 110 ms 是否由并发变化引起，不能直接断言。\n下一步：保持其余条件一致，以并发 1 复跑 run_003；本场景未提供复跑结果。\n所有图表必须标注“教学模拟数据”。';
save('data/meeting-brief.txt', brief);
blocks.push({ id: 'meeting-brief', title: '组会汇报 · 输出要求与待验证项', task: 'report', role: 'tool', raw: brief });
const state = { schema:1, id:'demo-northstar', title:'组会前一晚 · 缓存实验复盘（模拟）', mode:'demo', revision:0, activeTask:'compare', budget:16000,
  tasks:[{id:'shared',name:'共同约束'},{id:'compare',name:'比较缓存实验'},{id:'anomaly',name:'排查异常实验'},{id:'report',name:'准备组会图表'}],
  blocks:blocks.map(b=>({mode:'full',summary:'',pinned:false,protected:false,...b})), undo:[],activity:[],requests:[] };
validateState(state);
// Scenario smoke checks exercise the same request projection used by the demo.
const switched = plan(state, {type:'switch',task:'anomaly'}).next;
assert.equal(project(switched).find(b=>b.id==='run_001-log').mode,'archived');
assert.equal(project(switched).find(b=>b.id==='run_003-log').mode,'full');
assert.equal(project(switched).find(b=>b.id==='meeting-metrics').mode,'full');
assert.equal(switched.blocks.find(b=>b.id==='run_001-log').raw,state.blocks.find(b=>b.id==='run_001-log').raw);
save('demo-state.json', JSON.stringify(state,null,2)+'\n');
console.log('Created 9 teaching materials; p95 values: 80 / 48 / 110 ms. Schema and task-switch checks passed.');

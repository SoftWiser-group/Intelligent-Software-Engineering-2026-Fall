"""按价格加权统计各组 token 成本，并与总 token 数并列输出到轮次目录的 cost.json。

单价按每百万 token 计。usage 中 input 为未命中缓存的输入，cacheRead 为命中缓存的输入，
output 已包含 reasoning（思考）token，因此不再单独计价。Judge 调用的 token 不计入。
"""
import argparse, collections, json, statistics
from pathlib import Path

# 第三方价格汇总（2026-11）给出的 deepseek-flash 高峰时段价格，尚未与 DeepSeek 官方价格页核对。
# 低谷时段三项单价均为一半，三组之间的相对比较不受影响。
DEFAULT_PRICING = {
    'model': 'deepseek-flash',
    'currency': 'USD',
    'unit': 'per_1M_tokens',
    'tier': 'peak',
    'input_cache_miss': 0.30,
    'input_cache_hit': 0.006,
    'output': 1.20,
    'source': 'third-party aggregators (e.g. benchlm.ai/deepseek/api-pricing), 2026-11; not verified against the official DeepSeek pricing page',
}
GROUPS = ('G1', 'G2', 'G3')


def run_cost(tokens, pricing):
    """单次运行的加权成本（美元）。cacheWrite 按未命中输入计价；DeepSeek 不单独收取写缓存费用，通常为 0。"""
    miss = tokens.get('input', 0) + tokens.get('cacheWrite', 0)
    return (miss * pricing['input_cache_miss'] + tokens.get('cacheRead', 0) * pricing['input_cache_hit']
            + tokens.get('output', 0) * pricing['output']) / 1_000_000


def describe(rows, pricing):
    tokens = [r.get('tokens') or {} for r in rows]
    totals = [t.get('totalTokens', 0) for t in tokens]
    costs = [run_cost(t, pricing) for t in tokens]
    if not rows:
        return {'runs': 0}
    return {
        'runs': len(rows),
        'total_tokens': sum(totals),
        'mean_tokens': statistics.mean(totals),
        'median_tokens': statistics.median(totals),
        'tokens_breakdown': {k: sum(t.get(k, 0) for t in tokens) for k in ('input', 'cacheRead', 'cacheWrite', 'output')},
        'cost_usd': sum(costs),
        'mean_cost_usd': statistics.mean(costs),
        'median_cost_usd': statistics.median(costs),
    }


def compute(round_dir, pricing=None):
    """读取 summary.json 的逐题 rows，返回全部运行与配对运行两种口径的成本。"""
    round_dir = Path(round_dir)
    manifest = json.loads((round_dir / 'manifest.json').read_text())
    pricing = pricing or manifest.get('pricing') or DEFAULT_PRICING
    rows = json.loads((round_dir / 'summary.json').read_text())['rows']
    by_key = collections.defaultdict(dict)
    for r in rows:
        by_key[(r['task_id'], r['repeat'])][r['group']] = r
    paired = [rs for rs in by_key.values() if len(rs) == 3 and all(r['valid'] for r in rs.values())]
    return {
        'pricing': pricing,
        'all_runs': {g: describe([r for r in rows if r['group'] == g], pricing) for g in GROUPS},
        'paired': {g: describe([rs[g] for rs in paired], pricing) for g in GROUPS},
        'paired_task_repeats': len(paired),
    }


def write(round_dir, pricing=None):
    result = compute(round_dir, pricing)
    path = Path(round_dir) / 'cost.json'
    tmp = path.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    tmp.replace(path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rounds', nargs='+', type=Path)
    args = parser.parse_args()
    for round_dir in args.rounds:
        result = write(round_dir)
        print(f'== {round_dir.name}（配对 {result["paired_task_repeats"]} 题）')
        for scope in ('all_runs', 'paired'):
            for g, d in result[scope].items():
                if d['runs']:
                    print(f'  {scope:8} {g}: runs={d["runs"]:3} total={d["total_tokens"] / 1e6:6.2f}M '
                          f'median={d["median_tokens"] / 1e3:6.1f}k cost=${d["cost_usd"]:.3f} '
                          f'mean=${d["mean_cost_usd"] * 1000:.2f}m median=${d["median_cost_usd"] * 1000:.2f}m')


if __name__ == '__main__':
    main()

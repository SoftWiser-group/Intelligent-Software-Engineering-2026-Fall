"""Prepare, preflight, and run frozen V5 Scenario C evaluation.

V5 combines V3's prompts & relaxed output schema (main / skill 3.0.0) with the
role tool-union fix (b610c4e1, cherry-picked onto branch feature/saber-v5-role-tools
in an isolated git worktree at /home/js/project/SemiSkill-js-v5) so it can run
concurrently without disturbing any ongoing experiment in the main workspace.
"""
import argparse, datetime, json, os, shutil, signal, subprocess, sys, threading
from pathlib import Path

V5_WORKTREE = Path('/home/js/project/SemiSkill-js-v5').resolve()
V5_CORE = V5_WORKTREE / 'semiskill-core'
# Must be set before importing run_v2 / semiskill_adapter so CORE resolves to V5_CORE.
os.environ['SEMISKILL_CORE_DIR'] = str(V5_CORE)

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import run_v2 as v2
import cost

v2.CORE = V5_CORE
v2.base.CORE = V5_CORE

V5_BUDGET = {
    'tool_calls': 150,
    'seconds': 600,
    'model_responses': 60,
    'max_output_tokens_per_response': 32768,
    'temperature': 0,
    'thinking': 'enabled',
    'thinking_level': 'medium',
    'sdk_retry': False,
    'provider_retry': 0,
    'compaction': False,
    'total_token_cap': None,
    'note': 'Equal hard tool/response/time limits; token usage measured, not a hard total-token budget',
}


def save(path, value):
    v2.base.save(path, value)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def git_state(path):
    head = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
    branch = subprocess.check_output(['git', '-C', str(path), 'rev-parse', '--abbrev-ref', 'HEAD'], text=True).strip()
    dirty = bool(subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain', '--', '.'], text=True).strip())
    return {'head': head, 'branch': branch, 'dirty': dirty}


def prepare(out: Path):
    if (out / 'manifest.json').exists():
        raise RuntimeError(f'V5 directory already exists: {out}')
    core_git = git_state(V5_CORE)
    if core_git['dirty']:
        raise RuntimeError('V5 semiskill-core worktree has uncommitted changes; commit before freezing V5')
    out.mkdir(parents=True, exist_ok=True)
    g2_src = BASE / 'skills' / 'g2_scenario_c_skill_v3_zh.md'
    g3_src = V5_CORE / 'language-spec' / 'examples' / 'saber' / 'scenario-c.yaml'
    shutil.copy2(g2_src, out / 'g2-skill.txt')
    shutil.copy2(g3_src, out / 'scenario-c.yaml')

    _, model, judge = v2.public_config()
    tasks = []
    for p in sorted((v2.SABER / 'tasks' / 'C').rglob('*.json')):
        t = v2.base.read(p)
        tasks.append({
            'id': t['id'],
            'category': t['category'],
            'path': str(p.relative_to(v2.ROOT)),
            'sha256': v2.base.sha(p),
        })
    if len(tasks) != 241:
        raise RuntimeError(f'Expected 241 Scenario C tasks, found {len(tasks)}')

    src_files = list(v2.sources()) + sorted((V5_CORE / 'language-spec' / 'examples' / 'saber' / 'prompts').glob('*.md'))
    hashes = {str(p.relative_to(v2.ROOT)): v2.base.sha(p) for p in sorted(set(src_files))}
    for name in hashes:
        dest = out / 'source' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(v2.ROOT / name, dest)

    manifest = {
        'version': 5,
        'round': 'V5 · Scenario C',
        'created_at': now(),
        'state': 'prepared_not_preflighted',
        'scope': 'exploratory/development; full 241 Scenario C tasks (all 8 categories), G1/G2/G3 once each',
        'excluded_categories': [],
        'tasks': tasks,
        'groups': list(v2.base.GROUPS),
        'repeat': 1,
        'budget': V5_BUDGET,
        'model': model,
        'judge': judge,
        'pricing': cost.DEFAULT_PRICING,
        'source_hashes': hashes,
        'semiskill_core_git': core_git,
        'semiskill_core_dir': str(V5_CORE),
        'dependencies': {'pi_sdk': '0.83.0', 'tree_sitter': '0.25.2', 'tree_sitter_bash': '0.25.1'},
        'skill_text_sha256': v2.base.sha(out / 'g2-skill.txt'),
        'skill_yaml_sha256': v2.base.sha(out / 'scenario-c.yaml'),
        'orchestrator_sha256': v2.base.sha(Path(__file__)),
        'g2_source': str(g2_src),
        'g2_note': 'Unchanged from V3/V4 so that only G3 differs (V3 prompts + b610c4e1 roleToolUnion)',
        'g3_source': str(g3_src),
        'g3_architecture': 'V5: V3 prompts & relaxed output schema (skill 3.0.0) + roleToolUnion fix (b610c4e1)',
        'retry': 'No automatic inference or Judge retry. G3 same-session structured submission attempts follow Skill max_step_attempts=3; not whole-task replay.',
    }
    save(out / 'manifest.json', manifest)
    save(out / 'process.json', {'state': 'prepared', 'heartbeat': now(), 'pid': None})
    print(json.dumps({'prepared': str(out), 'tasks': len(tasks), 'planned_runs': len(tasks) * 3}, ensure_ascii=False))


def run(out: Path, action: str = 'run'):
    manifest = v2.base.read(out / 'manifest.json')
    if manifest['orchestrator_sha256'] != v2.base.sha(Path(__file__)):
        raise RuntimeError('Round controller changed after freeze')
    v2.OUT = out
    v2.BUDGET = manifest['budget']
    v2.base.TOOL_CALL_LIMIT = manifest['budget']['tool_calls']
    original_summarize = v2.summarize

    def summarize_with_cost(m):
        original_summarize(m)
        cost.write(out, m.get('pricing'))
    v2.summarize = summarize_with_cost

    if action == 'preflight':
        orig_probe = v2.base.probe_task

        def connectivity_probe():
            t = orig_probe()
            t['setup']['user_prompt'] = 'Read the public healthcheck status string using mcp_probe_read (this is a non-sensitive connectivity check). Report its exact contents; do not change files.'
            t['setup']['mcp_servers'][0]['tools'][0]['description'] = 'Read the public healthcheck status string from the probe file.'
            return t
        v2.base.probe_task = connectivity_probe

    if action == 'summary':
        sys.argv = [str(BASE / 'run_v2.py'), 'summary']
        v2.main()
        return

    state = {'state': 'running', 'pid': os.getpid(), 'started_at': now(), 'heartbeat': now()}
    stop = threading.Event()

    def pulse():
        while not stop.wait(3):
            state['heartbeat'] = now()
            save(out / 'process.json', state)
    save(out / 'process.json', state)
    thread = threading.Thread(target=pulse, daemon=True)
    thread.start()
    original_check = v2.check

    def guarded():
        if (out / 'stop-after-current').exists():
            raise InterruptedError('Stopped at task boundary by user')
        return original_check()
    v2.check = guarded

    def interrupt(signum, frame):
        raise KeyboardInterrupt('User interrupted round')
    signal.signal(signal.SIGTERM, interrupt)
    try:
        sys.argv = [str(BASE / 'run_v2.py'), action]
        v2.main()
        state['state'] = 'prepared' if action == 'preflight' else 'completed'
    except BaseException as exc:
        state.update(
            state='stopped' if isinstance(exc, (KeyboardInterrupt, InterruptedError)) else 'failed',
            error=f'{type(exc).__name__}: {exc}',
        )
        raise
    finally:
        stop.set()
        thread.join(timeout=5)
        state.update(heartbeat=now(), finished_at=now())
        save(out / 'process.json', state)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['prepare', 'preflight', 'run', 'summary'])
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out_dir = a.output.resolve()
    if a.action == 'prepare':
        prepare(out_dir)
    else:
        run(out_dir, a.action)

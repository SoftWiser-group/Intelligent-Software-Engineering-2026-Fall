"""Versioned runner: exact manifest, hashes, isolated sessions, bounded runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from dataset import ARMS, TRIALS, VERSION, build_trial

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def provider_failure(events):
    for event in events:
        error = event.get('reason', {}).get('error', {})
        if event.get('phase') == 'turn_end' and error.get('code') in {'QUOTA', 'AUTH', 'NO_ADAPTER'}:
            return error['code']
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--batch', default=datetime.now(ZoneInfo('Asia/Taipei')).strftime('%Y%m%d-%H%M%S'))
    parser.add_argument('--max-trials', type=int, default=0)
    parser.add_argument('--arms', nargs='+', choices=ARMS, default=list(ARMS))
    parser.add_argument('--dsh', type=Path, default=Path(os.environ.get('DSH_CLI', ROOT/'phase0/bin/dsh.cmd')))
    parser.add_argument('--timeout', type=int, default=240)
    args = parser.parse_args()
    if not args.batch.replace('-', '').replace('_', '').isalnum() or not args.batch.isascii():
        parser.error('batch must be an ASCII identifier')
    trials = [build_trial(s, n) for s, n in TRIALS]
    if args.max_trials:
        trials = trials[:args.max_trials]
    print(f'{VERSION}: {len(trials)} trials x {len(args.arms)} arms = {len(trials)*len(args.arms)} sessions', flush=True)
    if not args.run:
        print('Dry run; no files or model calls. Pass --run to execute.')
        return
    batch = ROOT/'phase6/runs'/args.batch
    batch.mkdir(parents=True, exist_ok=False)
    # mkdtemp uses a private Windows ACL that DSH's tool account cannot enter.
    # Inherit the Temp directory ACL, as the original PowerShell runner did.
    workspace_root = Path(tempfile.gettempdir())/f'course-fixed-{args.batch}'
    workspace_root.mkdir(exist_ok=False)
    resources = workspace_root/'resources'
    resources.mkdir()
    shutil.copyfile(ROOT/'phase6/dataset.py', resources/'dataset.py')
    sources = [*sorted((ROOT/'phase6').glob('*.py')), ROOT/'phase6/setup.ps1', ROOT/'phase3/analyze.py',
               *sorted((ROOT/'phase1/spill-retrieval').glob('*.mjs')), ROOT/'phase1/spill-retrieval/package.json']
    snapshots = batch/'sources'
    for source in sources:
        dest = snapshots/source.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    env = os.environ.copy()
    key = env.get('DEEPSEEK_API_KEY', '')
    if not key:
        for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('DEEPSEEK_API_KEY='):
                key = line.partition('=')[2].strip().strip('\"\'')
    if not key:
        raise SystemExit('DEEPSEEK_API_KEY not configured')
    env.update(DEEPSEEK_API_KEY=key, DSH_HOME=str(ROOT/'.dsh-home'), PYTHONIOENCODING='utf-8')
    # The command visible to the agent uses python; pin which interpreter it resolves.
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    config_files = list((ROOT/'.dsh-home/profiles').glob('course-fixed-*/cordis.patch.yml'))
    manifest = {'version': VERSION, 'batch': args.batch, 'arms': args.arms,
                'created_at': datetime.now(ZoneInfo('Asia/Taipei')).isoformat(),
                'python': sys.version, 'python_executable': sys.executable,
                'node_version': subprocess.check_output(['node', '--version'], text=True).strip(),
                'platform': sys.platform, 'dsh_cli': str(args.dsh), 'timeout_seconds': args.timeout,
                'workspace_root': str(workspace_root),
                'sources': {str(p.relative_to(ROOT)): sha(p) for p in sources},
                'profile_hashes': {p.parent.name: sha(p) for p in config_files},
                'profiles': {p.parent.name: p.read_text(encoding='utf-8-sig') for p in config_files},
                'trials': [{k: v for k, v in trial.items() if k != 'text'} |
                           {'output_sha256': hashlib.sha256(trial['text'].encode()).hexdigest()} for trial in trials],
                'order': [], 'design': 'post-URI-fix 0.1.1 same-batch replication on 12 previously used tasks; native vs tools vs actionable index; all arms rerun; cyclic balanced order; not a new holdout',
                'sampling_note': 'Resolved provider/model/settings captured on every actual model request in audit.ndjson.'}
    for i, trial in enumerate(trials):
        ordered = args.arms[i % len(args.arms):] + args.arms[:i % len(args.arms)]
        manifest['order'].extend({'trial': trial['trial_id'], 'arm': arm} for arm in ordered)
    write_json(batch/'manifest.json', manifest)
    for item in manifest['order']:
        trial = next(t for t in trials if t['trial_id'] == item['trial'])
        arm = item['arm']
        dest = batch/arm/trial['trial_id']
        dest.mkdir(parents=True)
        workspace = workspace_root/arm/trial['trial_id']
        workspace.mkdir(parents=True)
        (dest/'prompt.txt').write_text(trial['prompt'], encoding='ascii')
        env['COURSE_AUDIT_FILE'] = str(dest/'audit.ndjson')
        start = time.perf_counter()
        timed_out = False
        with (dest/'events.ndjson').open('wb') as stdout, (dest/'stderr.txt').open('wb') as stderr:
            process = subprocess.Popen([str(args.dsh), '--profile', f'course-fixed-{arm}', '--json', '-'],
                stdin=subprocess.PIPE, stdout=stdout, stderr=stderr, cwd=workspace, env=env)
            try:
                process.communicate(trial['prompt'].encode('ascii'), timeout=args.timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True)
                process.communicate()
        metadata = {'trial_id': trial['trial_id'], 'arm': arm, 'workspace': str(workspace),
                    'exit_code': process.returncode, 'timed_out': timed_out,
                    'elapsed_seconds': round(time.perf_counter()-start, 3)}
        write_json(dest/'run.json', metadata)
        print(f"{trial['trial_id']} {arm}: exit={process.returncode}, seconds={metadata['elapsed_seconds']}", flush=True)
        # Fail early for infrastructure errors; model/answer failures remain scored outcomes.
        if not (dest/'audit.ndjson').exists():
            raise SystemExit(f'Audit missing; batch stopped: {dest}')
        events = [json.loads(line) for line in (dest/'events.ndjson').read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        failure = provider_failure(events)
        if failure:
            raise SystemExit(f'External provider failure {failure}; batch stopped immediately. Preserve partial records; do not summarize performance: {dest}')
        if process.returncode != 0:
            raise SystemExit(f'CLI failed with exit {process.returncode}; batch stopped: {dest}')
    print(f'Completed: {batch}', flush=True)


if __name__ == '__main__':
    main()

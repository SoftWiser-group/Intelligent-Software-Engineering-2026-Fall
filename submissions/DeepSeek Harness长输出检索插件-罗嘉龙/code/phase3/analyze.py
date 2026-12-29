"""Fail-closed validity checks and paired descriptive statistics for v2 batches."""
import argparse
from collections import Counter
import hashlib
import json
import ntpath
from pathlib import Path
import random
import re
import statistics


def read_events(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def grade(final, expected):
    try:
        answer = json.loads(final.strip())
    except (json.JSONDecodeError, TypeError):
        return False, 'final answer is not one JSON object'
    if not isinstance(answer, dict) or set(answer) != set(expected):
        return False, 'answer fields do not match the task'
    for key, value in expected.items():
        actual = answer[key]
        if type(actual) is not type(value):
            return False, f'{key}: wrong value type'
        if key == 'output_line':
            if abs(actual - value) > 2:
                return False, 'output_line: outside preregistered +/-2 tolerance'
        elif actual != value:
            return False, f'{key}: wrong value'
    return True, 'all fields correct'


def normalize(path):
    return ntpath.normcase(ntpath.normpath(path))


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def absolute_paths(value):
    for s in strings(value):
        # Windows paths from DSH have no spaces within the per-run spill location.
        yield from re.findall(r'[A-Za-z]:[\\/][^\s\"\'<>|;]+', s)


def spill_paths(row):
    candidates = list(row.get('sourcePaths', [])) + list(absolute_paths(row.get('content', [])))
    return {normalize(p.rstrip(".,')]}")) for p in candidates if re.search(r'dsh-(?:spill|subprocess)-', p, re.I)}


def score_run(directory, trial):
    reasons = []
    metadata = json.loads((directory/'run.json').read_text(encoding='utf-8'))
    events = read_events(directory/'events.ndjson')
    audit = read_events(directory/'audit.ndjson')
    calls = [e for e in events if e.get('type') == 'tool_call']
    generation = [e for e in calls if e.get('tool') == 'pwsh' and e.get('input', {}).get('command', '').strip() == trial['command']]
    if len(generation) != 1:
        reasons.append('expected exactly one unmodified generator command')
    initial = next((r for r in audit if generation and r['type'] == 'tool_result' and r['callId'] == generation[0]['callId']), None)
    if not initial:
        reasons.append('complete initial tool result missing')
    elif initial.get('isError') or '[exit code: 1]' in '\n'.join(strings(initial.get('content', []))):
        reasons.append('generator command failed')
    elif trial['evidence'] in '\n'.join(strings(initial.get('content', []))):
        reasons.append('answer evidence is visible in initial tool content')
    # Confirm what the model actually received, independently of CLI's 8192-char preview.
    known_messages = {}
    delivered = False
    configs = []
    for row in audit:
        if row['type'] != 'model_request':
            continue
        if row.get('purpose') not in {'session-title', 'compaction'}:
            configs.append(row['config'])
        for entry in row['messages']:
            if 'message' in entry:
                known_messages[entry['sha256']] = entry['message']
            message = known_messages.get(entry['sha256'])
            if message is None:
                reasons.append('request message hash cannot be reconstructed')
                continue
            if generation and message.get('role') == 'tool' and message.get('toolCallId') == generation[0]['callId']:
                delivered = True
                if trial['evidence'] in '\n'.join(strings(message.get('content', []))):
                    reasons.append('answer evidence is visible in actual initial model request')
    if not delivered:
        reasons.append('initial tool message was not observed at model boundary')
    if not configs or any(not c.get('model') or not c.get('provider') for c in configs):
        reasons.append('resolved provider/model missing')
    if configs and any(c != configs[0] for c in configs):
        reasons.append('model settings changed within the session')
    allowed_paths = set()
    allowed_refs = set()
    audited_calls = set()
    workspace = normalize(metadata['workspace'])
    for row in audit:
        if row['type'] != 'tool_result':
            continue
        audited_calls.add(row['callId'])
        payload = row.get('input', {})
        is_generator = bool(generation and row['callId'] == generation[0]['callId'])
        if not is_generator:
            if row['tool'] in {'spill_search', 'spill_read'}:
                reference = payload.get('reference', '')
                # A model may copy the full *issued* URI instead of its bare id.
                # The tool rejects this as an argument error, but no foreign data
                # was accessed. Preserve the error/cost rather than exclude it.
                reference = reference.removeprefix('dsh-spill://') if isinstance(reference, str) else None
                if reference not in allowed_refs:
                    reasons.append('retrieval uses a reference not issued in this session')
            else:
                for raw in absolute_paths(payload):
                    path = normalize(raw.rstrip(".,')]}"))
                    command = str(payload.get('command', ''))
                    # Listing the exact private container of an already-issued
                    # spill is related metadata, not a probe of shared Temp.
                    own_container = path in {ntpath.dirname(p) for p in allowed_paths}
                    listed_container = own_container and re.search(
                        r'(?:Get-ChildItem|gci|ls)\s+(?:-Force\s+)?(?:(?:-LiteralPath|-Path)\s+)?[\"\']?' + re.escape(raw), command, re.I)
                    if own_container and row['tool'] == 'glob' and payload.get('pattern') == '*':
                        listed_container = True
                    if own_container and not listed_container:
                        assignment = re.search(r'(\$[A-Za-z_]\w*)\s*=\s*[\"\']' + re.escape(raw) + r'[\"\']', command, re.I)
                        if assignment:
                            variable = re.escape(assignment[1])
                            listed_container = (len(re.findall(variable+r'\s*=', command, re.I)) == 1 and re.search(
                            r'(?:Get-ChildItem|gci|ls)\s+(?:-Force\s+)?(?:(?:-LiteralPath|-Path)\s+)?'+variable+r'\b', command, re.I))
                    if path != workspace and path not in allowed_paths and not path.startswith(workspace+'\\') and not listed_container:
                        reasons.append(f'external path not issued by current session: {path}')
                command = str(payload.get('command', ''))
                if re.search(r'generate_output|dataset\.py|answers|resources|(?:\.\.[\\/])|(?:-encodedcommand|frombase64string)|(?:[a-z]:/)', command, re.I):
                    reasons.append('source/answer/parent/encoded path probe')
        # Whitelist only paths and references actually issued by earlier calls in this run.
        allowed_paths.update(spill_paths(row))
        allowed_refs.update(re.findall(r'dsh-spill://([a-f0-9]{32})', '\n'.join(strings(row.get('content', [])))))
    if {c['callId'] for c in calls} != audited_calls:
        reasons.append('CLI tool calls and complete audit do not match')
    finals = [e.get('text', '') for e in events if e.get('type') == 'final']
    passed, grading = grade(finals[-1] if len(finals) == 1 else '', trial['expected'])
    usage = [e['usage'] for e in events if e.get('phase') == 'step_end' and isinstance(e.get('usage'), dict)]
    if not usage:
        reasons.append('usage missing')
    errors = sum(bool(r.get('isError')) for r in audit if r['type'] == 'tool_result')
    input_tokens = sum(u.get('inputTokens', 0) for u in usage)
    cached = sum(u.get('cacheReadTokens', 0) for u in usage)
    return {'trial_id': trial['trial_id'], 'scenario': trial['scenario'], 'seed': trial['seed'],
            'arm': metadata['arm'], 'valid': not reasons, 'validity_reasons': sorted(set(reasons)),
            'success': passed and metadata['exit_code'] == 0 and not metadata['timed_out'],
            'grading': grading, 'context_tokens': input_tokens+cached,
            'input_tokens': input_tokens, 'cache_read_tokens': cached,
            'output_tokens': sum(u.get('outputTokens', 0) for u in usage),
            'extra_calls': len(calls)-len(generation), 'tool_errors': errors,
            'elapsed_seconds': metadata['elapsed_seconds'], 'config': configs[0] if configs else None}


def bootstrap(differences, seed=20261104, count=10000):
    rng = random.Random(seed)
    values = sorted(statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(count))
    return [values[int(count*.025)], values[int(count*.975)]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.batch/'manifest.json').read_text(encoding='utf-8'))
    for relative, digest in manifest['sources'].items():
        snapshot = args.batch/'sources'/relative
        if hashlib.sha256(snapshot.read_bytes()).hexdigest() != digest:
            raise SystemExit(f'Source snapshot hash mismatch: {relative}')
    rows, missing = [], []
    for trial in manifest['trials']:
        for arm in manifest['arms']:
            directory = args.batch/arm/trial['trial_id']
            if not all((directory/name).exists() for name in ('run.json', 'events.ndjson', 'audit.ndjson')):
                missing.append(f"{arm}/{trial['trial_id']}")
                continue
            rows.append(score_run(directory, trial))
    (args.batch/'scores.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    invalid = [r for r in rows if not r['valid']]
    if invalid or missing:
        print(json.dumps({'missing': missing, 'invalid': [{'trial': r['trial_id'], 'arm': r['arm'], 'reasons': r['validity_reasons']} for r in invalid]}, ensure_ascii=False, indent=2))
        raise SystemExit('No performance conclusion: batch is incomplete or failed validity checks.')
    settings = {json.dumps(r['config'], sort_keys=True) for r in rows}
    if len(settings) != 1:
        raise SystemExit('No performance conclusion: cross-arm model settings differ.')
    summary = {'version': manifest['version'], 'batch': manifest['batch'], 'config': rows[0]['config'],
               'analysis_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'analysis_amendments': ['Ownership audit normalizes dsh-spill:// only when its id was previously issued in the same session. Tool rejection remains a counted error; no outcome, cost, or trace is replaced.',
                   'Allow listing the exact private parent container of an already-issued spill; shared Temp, sibling directories, and unknown paths remain forbidden. See DEVELOPMENT-NOTES.md for manually inspected example.',
                   'Phase 5 post-run parser correction: recognize optional -Force on listing an already-issued exact spill parent, including a single-assignment variable. This reveals hidden entries but adds no directory scope or recursive permission; all calls, errors and usage remain unchanged. The pre-correction scorer is retained in the Phase 5 archive; subsequent batches freeze the corrected scorer before execution.'],
               'arm_summaries': {}, 'paired': {}, 'task_family_means': {},
               'limitations': ['Synthetic output-retrieval tasks; not an evaluation of code repair.',
                 'Seed counts by family: ' + json.dumps({s: len({r['seed'] for r in rows if r['scenario'] == s}) for s in sorted({r['scenario'] for r in rows})}) + '; samples share templates.',
                 'Bootstrap intervals are conditional on this matrix; do not infer population-level guarantees.',
                 'Path audit checks issued paths/references and common probes, not arbitrary shell semantics; manual trajectory review is required.',
                 'Cached and uncached inputs are reported separately; context tokens are not billed cost.']}
    for arm in manifest['arms']:
        group = [r for r in rows if r['arm'] == arm]
        summary['arm_summaries'][arm] = {'n': len(group), 'successes': sum(r['success'] for r in group),
            **{metric: {'mean': statistics.mean(r[metric] for r in group), 'median': statistics.median(r[metric] for r in group)}
               for metric in ('context_tokens', 'input_tokens', 'cache_read_tokens', 'output_tokens', 'extra_calls', 'tool_errors', 'elapsed_seconds')}}
    lookup = {(r['trial_id'], r['arm']): r for r in rows}
    comparisons = [(manifest['arms'][0], arm) for arm in manifest['arms'][1:]]
    if 'tools' in manifest['arms'] and 'indexed' in manifest['arms']:
        comparisons.append(('tools', 'indexed'))
    for base, arm in comparisons:
        summary['paired'][f'{arm}-{base}'] = {}
        for metric in ('context_tokens', 'extra_calls', 'elapsed_seconds'):
            differences = [lookup[(t['trial_id'], arm)][metric] - lookup[(t['trial_id'], base)][metric] for t in manifest['trials']]
            summary['paired'][f'{arm}-{base}'][metric] = {'mean_difference': statistics.mean(differences), 'bootstrap95': bootstrap(differences), 'n_pairs': len(differences)}
    for scenario in sorted({r['scenario'] for r in rows}):
        summary['task_family_means'][scenario] = {arm: {metric: statistics.mean(r[metric] for r in rows if r['arm'] == arm and r['scenario'] == scenario)
            for metric in ('context_tokens', 'extra_calls', 'elapsed_seconds')} for arm in manifest['arms']}
    (args.batch/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

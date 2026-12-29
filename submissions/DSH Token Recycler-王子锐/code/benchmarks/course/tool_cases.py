"""Deterministic tool fixtures for the v0.4.1 course evaluation.

The subject, its close distractor, answer, and position are generated separately
for each case. Five format families per category cross twenty layouts.
"""
from random import Random
import json
GROUPS = ('search', 'directory', 'log', 'test', 'diff', 'git', 'build', 'json', 'terminal', 'html')
FAMILIES = {'search': ['rg', 'rg-context', 'rg-json', 'native-grep', 'multi-path-grep'], 'directory': ['find', 'tree', 'ls-long', 'glob', 'rg-files'], 'log': ['trace-id', 'docker-trace', 'retry', 'native-log', 'sharded-trace'], 'test': ['pytest', 'jest', 'cargo', 'go', 'vitest'], 'diff': ['one-line', 'context', 'append', 'git-show', 'remove'], 'git': ['oneline', 'status-short', 'log-full', 'status-normal', 'commit-graph'], 'build': ['clang', 'cargo', 'eslint', 'tsc', 'linker'], 'json': ['array', 'nested', 'jsonl', 'short-object', 'pretty'], 'terminal': ['interleaved', 'redraw', 'ansi', 'warning', 'pwsh'], 'html': ['article', 'main', 'section', 'two-stories', 'form']}
SEED = 44859001
NAMES = ('thrush', 'willow', 'marlin', 'alder', 'river', 'bison', 'sycamore', 'linden', 'drift', 'opal', 'sable')
Q = {'search': 'In the search results, what verification code is recorded for {key}?', 'directory': 'What V-number is embedded in the archive filename for {key}?', 'log': 'For the task {key}, what verification code was recorded in the final result of its assigned trace?', 'test': 'What verification code was reported by the failing test {key}?', 'diff': 'In the patch for {key}.conf, what verification code appears in the {side} setting?', 'git': 'What verification code is associated with {key} in this Git output?', 'build': 'What verification code appears in the build diagnostic for {key}?', 'json': 'In the service inventory, what verification code belongs to the {key} record for zone {zone}?', 'terminal': 'What verification code is reported for {key} in its {kind} message?', 'html': 'According to the page, what verification code is assigned to {key} in its field report?'}

def dumps(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))

def rec(*parts):
    return {'record': list(parts)}

def seq(*parts):
    return {'sequence': list(parts)}

def case(group, i):
    g = GROUPS.index(group)
    fam = i % 5
    rep = i // 5
    rng = Random(SEED + 10109 * g + i)
    key = NAMES[(i * 7 + 3 * g) % len(NAMES)] + str(11 + rng.randrange(77)) + ('east', 'north', 'west', 'south')[rep % 4]
    zone = ('red', 'green', 'silver', 'blue', 'amber')[(i + g) % 5]
    n = rng.randint(8, 14) if rep in (1, 14) else rng.randint(84, 132) if rep % 3 else rng.randint(145, 206)
    position = (2, n // 2, n - 3, rng.randrange(2, n - 2))[(rep + fam) % 4]
    ids = rng.sample(range(100000, 999999), n * 2 + 20)
    codes = [f'V{x}' for x in ids]
    rival = key + '2'
    neighbours = [rival if k % 13 == 0 else NAMES[(k + g) % len(NAMES)] + f'{500 + k}' for k in range(n)]
    names = list(neighbours)
    names[position] = key
    gold = codes[position]
    facts = [rec(key, gold)]
    meta = {'tool': 'bash'}
    side = 'added'
    kind = 'completion'
    if group == 'search':
        cmds = ['rg -n inventory src', 'rg -C 1 inventory src', 'rg --json inventory src', '', 'grep -Rn inventory src']
        meta['command'] = cmds[fam]
        paths = [f'src/{zone}/component{k // 18}.cfg' for k in range(n)]
        content = [f'inventory subject={name} value={codes[k]} generated={k + 1} source=registry' for k, name in enumerate(names)]
        if fam == 2:
            lines = [dumps({'type': 'match', 'data': {'path': {'text': paths[k]}, 'lines': {'text': s + '\n'}, 'line_number': k + 1}}) for k, s in enumerate(content)]
        elif fam == 3:
            meta.update(tool='grep', path='src', pattern='inventory')
            lines = [f'Found {n} matches']
            prev = ''
            for k, s in enumerate(content):
                if paths[k] != prev:
                    lines += ['', paths[k]]
                    prev = paths[k]
                lines.append(f'Line {k + 1}: {s}')
        else:
            lines = [f'{paths[k]}:{k + 1}:{s}' for k, s in enumerate(content)]
            if fam == 1:
                lines = [t for k, s in enumerate(content) for t in [f'{paths[k]}-{2 * k + 1}-previous record inventory', f'{paths[k]}:{2 * k + 2}:{s}', '--']]
    elif group == 'directory':
        meta['command'] = ['find artifacts -type f', 'tree outputs', 'ls -l', '', 'rg --files artifacts'][fam]
        files = [f'{name}-{codes[k]}.archive' for k, name in enumerate(names)]
        facts = [rec(files[position])]
        if fam == 1:
            lines = ['outputs', *[('└── ' if k == n - 1 else '├── ') + f for k, f in enumerate(files)], f'0 directories, {n} files']
        elif fam == 2:
            lines = [f'-rw-r--r-- 1 builder archive {500 + k} Oct 19 10:47 {f}' for k, f in enumerate(files)]
        else:
            lines = [f'artifacts/{zone}/weekly{k // 10:02d}/{f}' for k, f in enumerate(files)]
            if fam == 3:
                meta['tool'] = 'glob'
                lines = [f'Found {n} files:', *lines]
    elif group == 'log':
        meta['command'] = ['tail -n 600 release.log', 'docker logs inventory', 'tail -n 500 tasks.log', '', ''][fam]
        tr = f'{rng.getrandbits(128):032x}' if fam == 4 else f'tx-{rng.randrange(110000, 910000)}'
        open_i = max(0, min(position, n - 5))
        close_i = rng.randrange(open_i + 4, n)
        field = ['trace_id', 'traceId', 'TRACE-ID', 'trace', 'trace.id'][fam]
        lines = [f'12:{k % 60:02d}:15 INFO trace_id=z{k:08d} worker={name} is sampling batch {k} observed={codes[k + n]}' for k, name in enumerate(neighbours)]
        lines[open_i] = f'12:01:40 INFO worker={key} assigned {field}={tr}'
        lines[open_i + 1] = f'12:01:41 INFO worker={rival} assigned {field}=near-{tr}'
        lines[open_i + 2] = f'12:01:42 WARN {field}=near-{tr} completed value={codes[n + 1]}'
        lines[close_i] = f'12:05:03 INFO {field}={tr} completed value={gold}'
        if fam == 2:
            lines[open_i + 3] = f'12:04:24 WARN {field}={tr} attempt failed retry scheduled value={codes[n + 4]}'
        facts = [rec(key, f'{field}={tr}'), rec(f'{field}={tr}', 'completed', gold)]
        if fam in (3, 4):
            meta.update(tool='grep', pattern='.', path='logs' if fam == 4 else 'worker.log')
            if fam == 3:
                lines = [f'Found {n} matches', '', 'worker.log', *[f'Line {k + 1}: {s}' for k, s in enumerate(lines)]]
            else:
                lines = [f'Found {n} matches', '', 'assign.log', *[f'Line {k + 1}: {s}' for k, s in enumerate(lines[:close_i])], '', 'result.log', *[f'Line {k + 1}: {s}' for k, s in enumerate(lines[close_i:])]]
    elif group == 'test':
        meta['command'] = ['pytest -vv', 'npx jest', 'cargo test', 'go test -v', 'npx vitest'][fam]
        lines = []
        failed = 0
        for k, name in enumerate(names):
            if k != position and k % (5 if rep % 4 == 2 else 17) != 0:
                lines.append([f'checks/{zone}.py::test_{name} PASSED', f'PASS {zone}/{name}.spec.js', f'test jobs::{name} ... ok', f'--- PASS: Test{name} (0.01s)', f'✓ suite/{name}.ts'][fam])
                continue
            failed += 1
            v = codes[k]
            if fam == 0:
                lines += [f'_______ {name} _______', f'E   AssertionError: expected record {v}']
            elif fam == 1:
                lines += [f'FAIL src/{zone}.spec.js', f'  ● {name}', f'    Expected: {v}']
            elif fam == 2:
                lines += [f'---- {name} stdout ----', f"thread '{name}' panicked at src/lib.rs:24: {v}"]
            elif fam == 3:
                lines += [f'=== RUN   {name}', f'    registry_test.go:53: {name} reported {v}', f'--- FAIL: {name} (0.01s)']
            else:
                lines += [f'   × {name}', f'     Expected: {v}']
        lines.append([f'{failed} failed, {n - failed} passed', f'Test Suites: {failed} failed, {n - failed} passed', f'test result: FAILED. {n - failed} passed; {failed} failed', 'FAIL registry 0.12s', f'Test Files  {failed} failed | {n - failed} passed'][fam])
        facts = [seq(key, gold)] if fam in (0, 1, 4) else [rec(key, gold)]
    elif group == 'diff':
        meta['command'] = 'git show' if fam == 3 else 'git diff --unified=2'
        lines = []
        if fam == 3:
            lines += ['commit e1078be578af55f9', 'Author: Builder', '', '    Refresh deployment registry', '']
        for k, name in enumerate(names):
            f = f'config/{name}.conf'
            hdr = ['@@ -1 +1 @@', '@@ -1,3 +1,3 @@', '@@ -0,0 +1 @@', '@@ -1 +1 @@', '@@ -1 +0,0 @@'][fam]
            block = [f'--- a/{f}', f'+++ b/{f}', hdr]
            new = f'+verification={codes[k]}'
            old = f'-verification={codes[k + n]}'
            if fam == 1:
                block += [' # calibration for registry', old, new, ' # end registry']
            elif fam == 2:
                block.append(new)
            elif fam == 4:
                block.append(f'-verification={codes[k]}')
            else:
                block.extend([old, new])
            if k == position:
                facts = [{'diff': {'path': f, 'change': block[-2] if fam == 1 else block[-1]}}]
            lines.extend(block)
        if fam == 4:
            side = 'removed'
    elif group == 'git':
        meta['command'] = ['git log --oneline', 'git status --short', 'git log', 'git status', 'git log --graph --oneline'][fam]
        lines = []
        codes_in_files = fam in (1, 3)
        if fam == 3:
            lines += ['On branch feature', 'Changes not staged for commit:']
        for k, name in enumerate(names):
            path = f'notes/{name}/{codes[k]}.txt'
            h = f'{rng.getrandbits(96):024x}'
            title = f'Publish {name} build verification {codes[k]}'
            if fam in (0, 4):
                lines.append(('* ' if fam == 4 else '') + h[:9] + ' ' + title)
            elif fam == 1:
                lines.append(('UU' if k % 31 == 0 else ' M') + f' {path}')
            elif fam == 2:
                lines.extend([f'commit {h}', 'Author: Publisher <publisher@example.invalid>', '', f'    {title}', ''])
            else:
                lines.append('        modified:   ' + path)
        if codes_in_files:
            facts = [rec(f'notes/{key}/{gold}.txt')]
    elif group == 'build':
        meta['command'] = ['clang -c app.c', 'cargo check', 'npx eslint src', 'tsc --build', 'make release'][fam]
        lines = []
        for k, name in enumerate(names):
            if k != position and k % (3 if rep % 4 == 1 else 11) != 0:
                lines.append(f'Checking module component{k} / generated obj/{name}/unit{k} for {zone} release')
                continue
            v = codes[k]
            if fam == 0:
                lines.append(f'src/{name}.cc:23:5: error: unknown registry symbol {v}')
            elif fam == 1:
                lines.extend([f'error[E0425]: cannot find {v}', f'  --> src/{name}.rs:51:8'])
            elif fam == 2:
                lines.extend([f'/work/{name}.js', f'  34:2  error  unchecked variable {v}'])
            elif fam == 3:
                lines.append(f'src/{name}.ts(27,4): error TS2304: cannot find {v}')
            else:
                lines.append(f'ld: {name} undefined reference to {v}')
        if fam in (1, 2):
            facts = [seq(gold, f'{key}.rs')] if fam == 1 else [seq(f'{key}.js', gold)]
    elif group == 'json':
        meta['command'] = 'curl -s inventory.invalid/snapshot'
        items = []
        for k, name in enumerate(names):
            z = zone if k == position or k % 3 == 0 else 'outer-zone'
            items.append({'item': name, 'zone': z, 'state': 'failed' if k % 17 == 0 else 'ready', 'verification': codes[k], 'age': k})
        items.insert(max(0, position - 2), {'item': key, 'zone': 'alternate-zone', 'verification': codes[n + 2], 'state': 'failed', 'age': 0})
        facts = [{'json': {'item': key, 'zone': zone, 'verification': gold}}]
        if fam == 2:
            lines = [dumps(x) for x in items]
        else:
            root = [items, {'origin': zone, 'snapshot': {'jobs': items}}, None, {'records': items, 'source': 'daily'}, items][fam]
            lines = [json.dumps(root, ensure_ascii=False, indent=2 if fam in (0, 4) else None)]
    elif group == 'terminal':
        meta['command'] = 'Get-InventoryProgress' if fam == 4 else './monitor-release'
        meta['tool'] = 'pwsh' if fam == 4 else 'bash'
        lines = []
        for k, name in enumerate(names):
            line = f'completed {name} verification={codes[k]}'
            if fam == 3 and k == position:
                line = f'warning subject={name} verification={codes[k]}'
            if fam == 0 and k % 9 == 0 and (k != position):
                line = f'running {name} phase=probe sample={k}'
            if fam in (1, 4):
                line = f'running {name} 21% complete\r' + line
            if fam == 1 and k % 2 == position % 2:
                line += f'\rrefresh task queue sequence={k}'
            if fam == 2:
                line = '\x1b[32m' + line + '\x1b[0m'
            lines.append(line)
        kind = 'warning' if fam == 3 else 'completion'
        facts = [rec('warning' if fam == 3 else 'completed', key, gold)]
    elif group == 'html':
        meta['command'] = 'curl -s https://reports.invalid/dispatch'
        lines = ['<html><body>', '<nav>' + ''.join((f'<a href="/archive/{k}">registry report {k}</a>' for k in range(n))) + '</nav>']
        tag = ['article', 'main', 'section', 'article', 'main'][fam]
        lines += ['<' + tag + '>']
        for k, name in enumerate(names):
            lines.append(f'<p>In the field report for {name}, unit {k} assigned {codes[k]} after checking the instrument calibration and cross-referencing the regional archive.</p>')
        lines += ['</' + tag + '>']
        if fam == 3:
            lines += ['<article>'] + [f'<p>An unrelated market review for {name} lists {codes[k + n]} and discusses supply planning, monitoring coverage, and the cost of replacement instruments.</p>' for k, name in enumerate(neighbours)] + ['</article>']
        if fam == 4:
            lines += ['<form><label>Reference<input name="ref"></label></form>']
        lines += ['</body></html>']
    text = '\n'.join(lines)
    cid = f'{group}-{i + 1:03}'
    q = Q[group].format(key=key, side=side, kind=kind, zone=zone) + ' Return the code only.'
    assert gold not in q
    return ({'id': cid, 'category': group, 'family': FAMILIES[group][fam], 'layout': rep, 'question': q, 'text': text, **meta}, {'id': cid, 'answer': gold, 'facts': facts})

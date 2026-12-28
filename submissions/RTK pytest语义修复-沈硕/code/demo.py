"""Offline, controlled execution-semantics demo using real pytest (POSIX only)."""
from pathlib import Path
import argparse, hashlib, html, json, os, platform, shlex, subprocess, sys, time

ARMS = ('native', 'baseline', 'patched', 'bypass')
OBSERVER = '''import json,os,sys
from pathlib import Path
from chosen_environment import ORIGIN
RECORDS=[]
def pytest_addoption(parser):
    parser.addoption('--probe-value',default='')
def pytest_runtest_logreport(report):
    RECORDS.append([report.nodeid,report.when,report.outcome])
def pytest_sessionfinish(session,exitstatus):
    Path(os.environ['DEMO_OBSERVATION']).write_text(json.dumps({
      'executable':sys.executable,'prefix':sys.prefix,'origin':ORIGIN,
      'cwd':os.path.realpath(os.getcwd()),'args':list(session.config.invocation_params.args),
      'selected':len(session.items),'records':RECORDS,'exit':int(exitstatus)}))
'''

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(argv, **kwargs):
    return subprocess.run(argv, capture_output=True, text=True, timeout=60, **kwargs)

def write_executable(path, text):
    path.write_text(text)
    path.chmod(0o755)

def create_environment(root, python, sites, name):
    destination = root / 'environments' / name
    subprocess.run([str(python), '-m', 'venv', '--without-pip', str(destination)],
                   check=True, capture_output=True, text=True, timeout=60)
    executable = destination / 'bin/python'
    result = run([str(executable), '-c', 'import site;print(site.getsitepackages()[0])'])
    result.check_returncode()
    site = Path(result.stdout.strip())
    (site / 'demo_dependencies.pth').write_text('\n'.join(sites) + '\n')
    (site / 'chosen_environment.py').write_text(f'ORIGIN={name!r}\n')
    (site / 'demo_observer.py').write_text(OBSERVER)
    # A console-script entry point, NOT python -m pytest. The shell trampoline
    # also works when the interpreter path contains spaces, like distlib's.
    write_executable(destination / 'bin/pytest',
        "#!/bin/sh\n'''exec' " + shlex.quote(str(executable)) + ' "$0" "$@"\n' +
        "' '''\nimport sys\nfrom pytest import console_main\nsys.exit(console_main())\n")
    check = run([str(executable), '-c', 'import pytest,chosen_environment;print(pytest.__version__)'])
    check.check_returncode()
    return destination

def render_report(root, rows, metadata):
    headings = ['用例', '原生', '旧 RTK', '补丁', '旁路']
    body = []
    for row in rows:
        cells = [html.escape(row['title'])]
        for arm in ARMS:
            r = row['arms'][arm]
            color = '#166534' if r['exit_matches'] else '#b91c1c'
            cells.append(f'<span style="color:{color}">{r["exit"]}</span><br>'
                         f'<small>参数{"一致" if r["argv_matches"] else "不同"} · '
                         f'{r["stdout_bytes"]} B</small>')
        details = ''.join('<details><summary>' + html.escape(arm) + '</summary><pre>' +
                         html.escape(row['arms'][arm]['effective']) + '</pre><a href="runs/' +
                         row['id'] + '/' + arm + '/stdout.txt">stdout</a> · <a href="runs/' +
                         row['id'] + '/' + arm + '/stderr.txt">stderr</a></details>' for arm in ARMS)
        body.append('<tr>' + ''.join('<td>' + c + '</td>' for c in cells) + '</tr>')
        body.append('<tr><td colspan="5">' + details + '</td></tr>')
    report = '''<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>RTK 执行一致性演示</title>
<style>body{font:16px/1.65 system-ui,sans-serif;max-width:1050px;margin:40px auto;padding:0 20px;color:#172033}
table{border-collapse:collapse;width:100%}th,td{padding:12px;border-bottom:1px solid #ddd;text-align:left}
small{color:#64748b}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f5f9;padding:12px}
details{margin:6px 0}h1{font-size:27px}.note{background:#eff6ff;padding:16px;border-radius:8px}</style>
<h1>RTK 的输出压缩是否改变了测试执行？</h1>
<p class="note">这是使用真实 pytest 的受控演示，包含人为构造的环境错配；不是公开缺陷样本或 Agent 解题成绩。
数字为进程退出码，0 表示通过；颜色表示是否与原生结果一致。B 为 stdout 的 UTF-8 字节数，不是 token 或费用。</p>
<p>四组运行同一条原始命令；旧版与补丁通过各自的重写器处理。旁路直接执行原命令。
未知或需要额外批准的重写不会被此演示擅自执行。独立权限配置仅限演示目录。</p><table><thead><tr>'''
    report += ''.join('<th>' + x + '</th>' for x in headings) + '</tr></thead><tbody>'
    report += ''.join(body) + '</tbody></table><h2>本机验证</h2><pre>'
    report += html.escape(json.dumps(metadata, ensure_ascii=False, indent=2)) + '</pre></html>'
    (root / 'report.html').write_text(report)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, default=Path(sys.executable), help='Python already containing pytest')
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--patched', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='A new directory, never overwritten')
    args = parser.parse_args()
    if os.name != 'posix':
        parser.error('This demonstration currently supports macOS/Linux only')
    # absolute() deliberately preserves venv symlinks; resolve() would change
    # the selected interpreter and invalidate the comparison.
    python, baseline, patched = [p.absolute() for p in (args.python, args.baseline, args.patched)]
    for path in (python, baseline, patched):
        if not path.is_file() or not os.access(path, os.X_OK):
            parser.error(f'Executable missing: {path}')
    root = args.output.absolute()
    if root.exists():
        parser.error('Output directory already exists; choose a new directory')
    probe = run([str(python), '-c',
        'import json,site,sys,pytest;print(json.dumps(dict(python=sys.version,pytest=pytest.__version__,sites=site.getsitepackages())))'])
    if probe.returncode:
        parser.error('The selected Python must already have pytest installed; no packages were downloaded')
    versions = json.loads(probe.stdout)
    root.mkdir(parents=True)
    environments = {n: create_environment(root, python, versions['sites'], n) for n in ('A', 'B')}
    shim = root / 'python-shim'
    shim.mkdir()
    write_executable(shim / 'python', '#!/bin/sh\nexec ' +
                     shlex.quote(str(environments['A'] / 'bin/python')) + ' "$@"\n')
    label = "空格 'quoted' ; $(literal)"
    cases = [
        dict(id='aligned', title='正常对齐环境', expected='A', conflict=False, test='test_env.py', exit=0),
        dict(id='false_failure', title='错配：错误失败', expected='A', conflict=True, test='test_env.py', exit=0),
        dict(id='false_success', title='错配：错误成功', expected='B', conflict=True, test='test_env.py', exit=1),
        dict(id='cwd_import', title='同一环境：根目录模块导入', expected='A', conflict=False, test='test_import.py', exit=0),
        dict(id='quoted_arguments', title='复杂参数 + 20 个正常测试', expected='A', conflict=False, test='test_values.py', exit=0,
             extra=['--probe-value', label]),
        dict(id='stdin', title='标准输入传递', expected='A', conflict=False, test='test_stdin.py', exit=0,
             extra=['-s'], stdin='input payload\n'),
        dict(id='explicit_path', title='含空格的解释器绝对路径', expected='A', conflict=True, test='test_env.py', exit=0,
             explicit=True),
    ]
    # The interpreter is a symlink in a directory with spaces, a real venv path.
    alias = root / 'selected environment'
    alias.symlink_to(environments['A'], target_is_directory=True)
    claude = root / 'isolated-claude'
    claude.mkdir()
    dump(claude / 'settings.json', {'permissions': {'allow': ['Bash(*)']}})
    fixtures = {}
    for case in cases:
        cwd = root / 'fixtures' / case['id']
        (cwd / 'tests').mkdir(parents=True)
        sources = {
            'root_helper.py': 'VALUE=42\n',
            'tests/test_env.py': 'import os\nfrom chosen_environment import ORIGIN\ndef test_environment():\n    assert ORIGIN==os.environ["DEMO_EXPECTED"]\n',
            'tests/test_import.py': 'import root_helper\ndef test_import():\n    assert root_helper.VALUE==42\n',
            'tests/test_values.py': 'import os,pytest\n@pytest.mark.parametrize("value",range(20))\ndef test_values(value,request):\n    assert request.config.getoption("--probe-value")==os.environ["DEMO_LABEL"]\n',
            'tests/test_stdin.py': 'import sys\ndef test_stdin():\n    assert sys.stdin.read()=="input payload\\n"\n',
        }
        for name, content in sources.items():
            path = cwd / name
            path.write_text(content)
            fixtures[str(path.relative_to(root))] = digest(path)
        program = str(alias / 'bin/python') if case.get('explicit') else 'python'
        case['argv'] = [program, '-m', 'pytest', 'tests/' + case['test'], *case.get('extra', [])]
    metadata = {'python': versions['python'], 'pytest': versions['pytest'], 'platform': platform.platform(),
                'baseline_sha256': digest(baseline), 'patched_sha256': digest(patched),
                'script_sha256': digest(Path(__file__)), 'controlled_fixture': True, 'model_api_calls': 0}
    dump(root / 'inputs.json', {'metadata': metadata, 'cases': cases, 'fixture_hashes': fixtures})
    rows = []
    for case in cases:
        results = {}
        cwd = root / 'fixtures' / case['id']
        for arm in ARMS:
            binary = patched if arm == 'patched' else baseline
            area = root / 'runs' / case['id'] / arm
            (area / 'bin').mkdir(parents=True)
            (area / 'bin/rtk').symlink_to(binary)
            env = {k: os.environ[k] for k in ('HOME', 'TMPDIR', 'LANG') if k in os.environ}
            env.update(PATH=os.pathsep.join(map(str, [area / 'bin', shim,
                environments['B' if case['conflict'] else 'A'] / 'bin', Path('/usr/bin'), Path('/bin')])) ,
                PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTEST_ADDOPTS='', PYTEST_PLUGINS='demo_observer',
                PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', NO_COLOR='1',
                DEMO_EXPECTED=case['expected'], DEMO_LABEL=label, DEMO_OBSERVATION=str(area / 'observation.json'),
                CLAUDE_CONFIG_DIR=str(claude), RTK_CONFIG_DIR=str(root / 'isolated-rtk-config'),
                RTK_DB_PATH=str(area / 'rtk.db'), RTK_RECALL_DB=str(area / 'recall.db'),
                RTK_TEE_DIR=str(area / 'tee'), RTK_TELEMETRY_DISABLED='1', RTK_SUPPRESS_HOOK_WARNING='1', RTK_NO_TOML='1')
            original = shlex.join(case['argv'])
            effective, rewrite = original, None
            if arm in ('baseline', 'patched'):
                rw = run([str(binary), 'rewrite', original], cwd=cwd, env=env)
                rewrite = {'exit': rw.returncode, 'stdout': rw.stdout, 'stderr': rw.stderr}
                dump(area / 'rewrite.json', rewrite)
                if rw.returncode not in (0, 1):
                    raise RuntimeError(f'Rewrite did not allow execution: {case["id"]}/{arm}; see rewrite.json')
                if rw.returncode == 0 and rw.stdout.strip():
                    effective = rw.stdout.strip()
            elif arm == 'bypass':
                effective = shlex.join([str(baseline), 'bypass', *case['argv']])
            start = time.monotonic()
            proc = run(['/bin/sh', '-c', effective], cwd=cwd, env=env, input=case.get('stdin', ''))
            (area / 'stdout.txt').write_text(proc.stdout)
            (area / 'stderr.txt').write_text(proc.stderr)
            obs_path = area / 'observation.json'
            observation = json.loads(obs_path.read_text()) if obs_path.exists() else None
            results[arm] = dict(original=original, effective=effective, exit=proc.returncode,
                seconds=time.monotonic()-start, stdout_bytes=len(proc.stdout.encode()),
                stderr_bytes=len(proc.stderr.encode()), observation=observation, rewrite=rewrite)
        native = results['native']
        for arm, result in results.items():
            result['exit_matches'] = result['exit'] == native['exit']
            result['argv_matches'] = bool(result['observation'] and native['observation'] and
                                          result['observation']['args'] == native['observation']['args'])
            result['strict_match'] = result['exit_matches'] and result['observation'] == native['observation']
        row = {'id': case['id'], 'title': case['title'], 'expected_native_exit': case['exit'], 'arms': results}
        rows.append(row)
        dump(root / 'results.json', rows)
        print(case['id'], {a: r['exit'] for a, r in results.items()}, flush=True)
    assert all(digest(root / name) == value for name, value in fixtures.items()), 'Fixture changed'
    expected_baseline = {'aligned': 0, 'false_failure': 1, 'false_success': 0, 'cwd_import': 2}
    valid = all(row['arms']['native']['exit'] == row['expected_native_exit'] and
                row['arms']['patched']['strict_match'] for row in rows)
    regressions_reproduced = all(row['arms']['baseline']['exit'] == expected_baseline[row['id']]
                                for row in rows if row['id'] in expected_baseline)
    summary = {'metadata': metadata, 'cases': len(rows), 'process_executions': len(rows)*len(ARMS),
               'patched_strict_matches': sum(r['arms']['patched']['strict_match'] for r in rows),
               'fixture_hashes_unchanged': True, 'known_baseline_outcomes_reproduced': regressions_reproduced,
               'all_checks_passed': valid and regressions_reproduced}
    dump(root / 'summary.json', summary)
    render_report(root, rows, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print('Report:', root / 'report.html')
    if not summary['all_checks_passed']:
        raise SystemExit('Demo verification failed; inspect saved results (no output was overwritten)')

if __name__ == '__main__':
    main()

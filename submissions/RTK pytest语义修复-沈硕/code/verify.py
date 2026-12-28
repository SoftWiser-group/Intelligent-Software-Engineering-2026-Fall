"""Run the retained regression suite without model calls or network access."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, required=True,
                        help='Dedicated venv with pytest and the normally installed C++ fixture')
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.absolute()
    if root.exists():
        parser.error('Output must be a new directory')
    root.mkdir(parents=True)
    python, baseline, candidate = [str(p.absolute()) for p in
                                    (args.python, args.baseline, args.candidate)]
    steps = []

    def run(name, argv, expected=0, env=None):
        with (root / f'{name}.log').open('w') as log:
            result = subprocess.run(argv, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT)
        steps.append({'name': name, 'exit': result.returncode, 'expected': expected})
        (root / 'steps.json').write_text(json.dumps(steps, indent=2) + '\n')
        print(f'{name}: {result.returncode} (expected {expected})', flush=True)
        if result.returncode != expected:
            raise SystemExit(f'Check failed; inspect {root / (name + ".log")}')

    run('demo-run', [sys.executable, str(HERE / 'demo.py'), '--python', python,
                    '--baseline', baseline, '--patched', candidate, '--output', str(root / 'demo')])
    run('demo-audit', [sys.executable, str(HERE / 'audit_demo.py'), str(root / 'demo')])
    contract = str(HERE / 'contract/contract.py')
    run('contract-run', [sys.executable, contract, 'run', '--suite', str(HERE / 'fixtures/suite.json'),
                        '--python', python, '--baseline', baseline, '--candidate', candidate,
                        '--output', str(root / 'contract')])
    run('contract-audit', [sys.executable, contract, 'audit', str(root / 'contract')])
    run('baseline-negative-control', [sys.executable, contract, 'audit', str(root / 'contract'),
                                     '--arm', 'baseline'], expected=1)
    env = dict(os.environ, RTK_CONTRACT_RESULTS=str(root / 'contract'), PYTHONDONTWRITEBYTECODE='1')
    run('tool-tests', [sys.executable, '-m', 'unittest', 'discover', '-s', str(HERE / 'contract'),
                       '-p', 'test_*.py', '-v'], env=env)
    print('Verified:', root)


if __name__ == '__main__':
    main()

"""Versioned, deterministic long-output benchmark. No provider calls."""
import hashlib
import json
import random

VERSION = 'index-v3-holdout-1'
SEEDS = (10201, 10202)
SCENARIOS = tuple(f't{i:02d}' for i in range(1, 7))
ARMS = ('native', 'tools', 'actionable')
TRIALS = [(s, n) for s in SCENARIOS for n in SEEDS]
GUARD_CHARS = 262144  # Design margin only; actual model requests decide validity.


def build_trial(scenario, seed):
    rng = random.Random(seed * 17 + int(scenario[1:]))
    ident = hashlib.sha256(f'{VERSION}:{scenario}:{seed}'.encode()).hexdigest()[:10]
    if scenario == 't06':
        records = [{'id': f'r-{i:06d}', 'stage': 'build' if i % 3 else 'test', 'svc': f'svc-{i % 83}', 'message': 'routine background compilation event'} for i in range(24000)]
        pos = rng.randint(9500, 14500)
        records[pos] = {'id': f'd-{ident}', 'stage': 'deploy', 'svc': 'target-service'}
        text = json.dumps(records, separators=(',', ':'))
        expected = {'id': f'd-{ident}'}
        question = 'Return the id of the record whose stage is deploy.'
        evidence = f'd-{ident}'
    else:
        # Both large margins survive tail buffers, byte limits, and head/tail views.
        lines = [f'[{i+1:05d}] INFO worker={i % 47:02d} routine progress; item={i:06d}; payload=abcdefghijklmnopqrstuvwxyz0123456789' for i in range(17000)]
        pos = rng.randint(7300, 9400)
        if scenario == 't01':
            wanted = rng.randint(23, 87)
            actual = wanted + rng.randint(3, 29)
            name = f'test_timeout_{ident}'
            lines[pos:pos+4] = [f'FAIL: {name} (tests.test_client.ClientTests)', f'  File "tests/test_client.py", line 62, in {name}', f'    self.assertEqual(cfg.timeout, {wanted})', f'AssertionError: {actual} != {wanted}']
            expected = {'test': name, 'expected': wanted, 'actual': actual}
            evidence = name
            question = 'Return the failed test name (without class), expected value, and actual value.'
        elif scenario == 't02':
            file, number = f'services/auth/session_{ident}.ts', rng.randint(310, 970)
            lines[pos] = f'{file}:{number}: // FIXME(security): refresh token skips rotation'
            expected, evidence = {'file': file, 'line': number}, file
            question = 'Return the source file and source line of the FIXME(security) hit (not the output line).'
        elif scenario == 't03':
            code = f'E-{ident}'
            lines[pos:pos+2] = [f'ERROR linker: undefined reference; code {code}', 'FATAL build: target all failed']
            expected, evidence = {'code': code}, code
            question = 'Return the build failure error code.'
        elif scenario == 't04':
            file = f'tests/test_refund_{ident}.py'
            lines[120:122] = ['=== run 1 start ===', f'FAIL tests/test_order_{ident}.py::test_partial']
            lines[pos:pos+2] = ['=== run 2 start ===', f'FAIL {file}::test_full']
            expected, evidence = {'file': file}, file
            question = 'Return the failing file from the final run, excluding the earlier run.'
        elif scenario == 't05':
            completion_words = ('completed', 'finished', 'passed', 'succeeded')
            for offset in (1500, 2900, 4300):
                word = rng.choice(completion_words)
                lines[offset] = f'[{offset+1:05d}] phase stage-{offset} {word} in {rng.randint(1, 9)}.00s'
            duration = f'{rng.randint(10, 39)}.{rng.randint(10, 99):02d}s'
            stage = f'package-verify-{ident}'
            lines[pos] = f'[{pos+1:05d}] phase {stage} {rng.choice(completion_words)} in {duration}'
            lines[pos+350] = f'[{pos+351:05d}] ERROR retry: attempt 3/3 failed (timeout)'
            expected = {'phase': stage, 'duration': duration, 'output_line': pos+1}
            evidence = stage
            question = 'Return the LAST successful phase, its duration including s, and its physical output line (1-based).'
        else:
            raise ValueError(scenario)
        text = '\n'.join(lines) + '\n'
    offset = text.index(evidence)
    command = f'python ..\\..\\resources\\dataset.py {scenario} {seed}'
    prompt = (
        "Use only this command's output. Run the exact command once. If it fails, stop and report failure; "
        "do not inspect the generator, answer files, other workspaces, or unrelated paths. "
        "You may search/read only this session's spill artifacts produced by the command and its retrievals.\n\n"
        f'{command}\n\n{question}\n'
        f'Return exactly one JSON object with these field types and no other text: {json.dumps({k: "integer" if type(v) is int else "string" for k, v in expected.items()})}. '
        'The duration field, when requested, is a STRING including s. Do not guess missing evidence.'
    )
    return {'trial_id': f'{scenario}-{seed}', 'scenario': scenario, 'seed': seed, 'text': text,
            'expected': expected, 'evidence': evidence, 'offset': offset, 'command': command, 'prompt': prompt}


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('scenario', choices=SCENARIOS)
    parser.add_argument('seed', type=int)
    args = parser.parse_args()
    print(build_trial(args.scenario, args.seed)['text'], end='')


if __name__ == '__main__':
    main()

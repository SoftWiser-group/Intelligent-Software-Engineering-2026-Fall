from dataset import GUARD_CHARS, TRIALS, build_trial


def main():
    evidence = set()
    for scenario, seed in TRIALS:
        trial = build_trial(scenario, seed)
        assert trial['offset'] > GUARD_CHARS
        assert len(trial['text'])-trial['offset'] > GUARD_CHARS
        assert trial['evidence'] not in trial['prompt']
        assert trial['evidence'] not in evidence
        evidence.add(trial['evidence'])
        assert trial['prompt'].isascii()
        if scenario == 't05':
            line = trial['text'].splitlines()[trial['expected']['output_line']-1]
            assert trial['expected']['phase'] in line
            assert trial['expected']['duration'] in line
    print(f'PASS: {len(TRIALS)} replication tasks, hidden-evidence margins and explicit answer types.')
    print('Runtime visibility must still pass the unchanged Phase 3 model-boundary audit.')


if __name__ == '__main__':
    main()

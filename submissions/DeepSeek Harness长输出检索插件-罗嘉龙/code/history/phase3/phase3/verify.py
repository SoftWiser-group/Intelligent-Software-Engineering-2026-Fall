"""Static design checks are necessary but do not prove model-view invisibility."""
from dataset import GUARD_CHARS, TRIALS, build_trial


def main():
    answers = set()
    for scenario, seed in TRIALS:
        t = build_trial(scenario, seed)
        assert t['text'].count(t['evidence']) >= 1
        assert t['offset'] > GUARD_CHARS, t['trial_id']
        assert len(t['text'])-t['offset'] > GUARD_CHARS, t['trial_id']
        assert t['evidence'] not in t['prompt'], t['trial_id']
        assert t['prompt'].isascii()
        assert t['evidence'] not in answers
        answers.add(t['evidence'])
        if scenario == 't05':
            line = t['text'].splitlines()[t['expected']['output_line']-1]
            assert t['expected']['phase'] in line
            assert str(t['expected']['output_line']) in line
    print(f'PASS: {len(TRIALS)} deterministic tasks; unique identities; >=256 KiB margins.')
    print('Not a visibility verdict. Actual full tool messages and model requests must pass analyze.py.')


if __name__ == '__main__':
    main()

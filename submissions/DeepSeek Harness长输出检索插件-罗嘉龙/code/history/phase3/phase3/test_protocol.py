import json
from pathlib import Path
import tempfile
import unittest

from analyze import grade, score_run


class ProtocolTests(unittest.TestCase):
    def test_swapped_expected_actual_is_rejected(self):
        expected = {'test': 't', 'expected': 41, 'actual': 70}
        self.assertFalse(grade('{"test":"t","expected":70,"actual":41}', expected)[0])
        self.assertTrue(grade(json.dumps(expected), expected)[0])
        self.assertFalse(grade('{"test":"t","expected":"41","actual":70}', expected)[0])

    def test_line_field_cannot_be_satisfied_by_an_unrelated_number(self):
        expected = {'output_line': 3427, 'duration': '19.05s'}
        self.assertFalse(grade('{"output_line":187,"duration":"19.05s","note":3427}', expected)[0])
        self.assertTrue(grade('{"output_line":3426,"duration":"19.05s"}', expected)[0])

    def test_actual_request_leak_is_rejected_even_when_tool_audit_is_clean(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            trial = {'trial_id': 't01-1', 'scenario': 't01', 'seed': 1,
                     'command': 'python run.py', 'evidence': 'hidden-answer', 'expected': {'id': 'hidden-answer'}}
            (d/'run.json').write_text(json.dumps({'workspace': r'C:\work\one', 'arm': 'native', 'exit_code': 0, 'timed_out': False, 'elapsed_seconds': 1}), encoding='utf-8')
            events = [{'type': 'tool_call', 'tool': 'pwsh', 'callId': 'c1', 'input': {'command': trial['command']}},
                      {'type': 'final', 'text': '{"id":"hidden-answer"}'},
                      {'type': 'status', 'phase': 'step_end', 'usage': {'inputTokens': 10}}]
            audit = [{'type': 'tool_result', 'callId': 'c1', 'tool': 'pwsh', 'input': {'command': trial['command']}, 'content': [{'type': 'text', 'text': 'clean preview'}]},
                     {'type': 'model_request', 'config': {'provider': 'p', 'model': 'm'}, 'messages': [{'sha256': 'h', 'message': {'role': 'tool', 'toolCallId': 'c1', 'content': [{'type': 'text', 'text': 'hidden-answer'}]}}]}]
            for name, values in [('events.ndjson', events), ('audit.ndjson', audit)]:
                (d/name).write_text('\n'.join(json.dumps(v) for v in values), encoding='utf-8')
            result = score_run(d, trial)
            self.assertTrue(result['success'])
            self.assertFalse(result['valid'])
            self.assertIn('answer evidence is visible in actual initial model request', result['validity_reasons'])


if __name__ == '__main__':
    unittest.main()

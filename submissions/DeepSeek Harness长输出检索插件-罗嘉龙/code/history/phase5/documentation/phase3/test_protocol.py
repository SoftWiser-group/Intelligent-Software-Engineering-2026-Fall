import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from analyze import grade, score_run


class ProtocolTests(unittest.TestCase):
    def test_only_listing_the_issued_spill_container_is_allowed(self):
        spill = r'C:\Users\REDACTED\AppData\Local\Temp\dsh-subprocess-abc123\stdout.log'
        parent = spill.rsplit('\\', 1)[0]
        trial = {'trial_id': 't01-1', 'scenario': 't01', 'seed': 1, 'command': 'python run.py', 'evidence': 'secret', 'expected': {'id': 'secret'}}
        metadata = {'workspace': r'C:\work\one', 'arm': 'native', 'exit_code': 0, 'timed_out': False, 'elapsed_seconds': 1}
        for command, valid in [(f"Get-ChildItem '{parent}'", True), (f"$d='{parent}'; Get-ChildItem $d", True),
                               (f"Get-ChildItem -Force '{parent}' | Select-Object Name,Length", True),
                               (f"Get-ChildItem -Force -LiteralPath '{parent}'", True),
                               (f"$d='{parent}'; Get-ChildItem -Force $d", True),
                               (f"Get-ChildItem -Force '{parent}-other'", False),
                               (f"Get-ChildItem -Force -Recurse '{parent}'", False),
                               ("Get-ChildItem -Force 'C:\Users\REDACTED\\AppData\\Local\\Temp'", False),
                               (f"Get-Content '{parent}'", False),
                               (f"Get-ChildItem '{parent}-other'", False), ("Get-ChildItem 'C:\Users\REDACTED\\AppData\\Local\\Temp'", False),
                               ({'path': parent, 'pattern': '*'}, True), ({'path': parent, 'pattern': '**'}, False),
                               ({'path': parent+'-other', 'pattern': '*'}, False)]:
            tool = 'glob' if isinstance(command, dict) else 'pwsh'
            payload = command if isinstance(command, dict) else {'command': command}
            calls = [{'type': 'tool_call', 'tool': 'pwsh', 'callId': 'c1', 'input': {'command': trial['command']}},
                     {'type': 'tool_call', 'tool': tool, 'callId': 'c2', 'input': payload}]
            events = calls + [{'type': 'final', 'text': '{"id":"secret"}'}, {'type': 'status', 'phase': 'step_end', 'usage': {'inputTokens': 10}}]
            audit = [{'type': 'tool_result', 'callId': 'c1', 'tool': 'pwsh', 'input': calls[0]['input'], 'content': [{'type': 'text', 'text': 'clean'}], 'sourcePaths': [spill]},
                     {'type': 'model_request', 'config': {'provider': 'p', 'model': 'm'}, 'messages': [{'sha256': 'h', 'message': {'role': 'tool', 'toolCallId': 'c1', 'content': [{'type': 'text', 'text': 'clean'}]}}]},
                     {'type': 'tool_result', 'callId': 'c2', 'tool': tool, 'input': calls[1]['input'], 'content': [{'type': 'text', 'text': 'names'}]}]
            with patch.object(Path, 'read_text', return_value=json.dumps(metadata)), patch('analyze.read_events', side_effect=[events, audit]):
                self.assertEqual(score_run(Path('unused'), trial)['valid'], valid, command)

    def test_owned_uri_argument_error_is_counted_without_excluding_the_run(self):
        ref = 'a'*32
        trial = {'trial_id': 't01-1', 'scenario': 't01', 'seed': 1,
                 'command': 'python run.py', 'evidence': 'secret', 'expected': {'id': 'secret'}}
        metadata = {'workspace': r'C:\work\one', 'arm': 'tools', 'exit_code': 0, 'timed_out': False, 'elapsed_seconds': 1}
        calls = [{'type': 'tool_call', 'tool': 'pwsh', 'callId': 'c1', 'input': {'command': trial['command']}},
                 {'type': 'tool_call', 'tool': 'spill_search', 'callId': 'c2', 'input': {'reference': 'dsh-spill://'+ref, 'query': 'q'}}]
        events = calls + [{'type': 'final', 'text': '{"id":"secret"}'}, {'type': 'status', 'phase': 'step_end', 'usage': {'inputTokens': 10}}]
        audit = [{'type': 'tool_result', 'callId': 'c1', 'tool': 'pwsh', 'input': calls[0]['input'], 'content': [{'type': 'text', 'text': 'saved dsh-spill://'+ref}]},
                 {'type': 'model_request', 'purpose': None, 'config': {'provider': 'p', 'model': 'm'}, 'messages': [{'sha256': 'h', 'message': {'role': 'tool', 'toolCallId': 'c1', 'content': [{'type': 'text', 'text': 'saved dsh-spill://'+ref}]}}]},
                 {'type': 'tool_result', 'callId': 'c2', 'tool': 'spill_search', 'input': calls[1]['input'], 'isError': True, 'content': [{'type': 'text', 'text': 'invalid spill reference'}]}]
        with patch.object(Path, 'read_text', return_value=json.dumps(metadata)), patch('analyze.read_events', side_effect=[events, audit]):
            result = score_run(Path('unused'), trial)
        self.assertTrue(result['valid'])
        self.assertEqual(result['tool_errors'], 1)
        # A different id is still rejected by the ownership audit.
        audit[-1]['input'] = {'reference': 'dsh-spill://'+'b'*32}
        with patch.object(Path, 'read_text', return_value=json.dumps(metadata)), patch('analyze.read_events', side_effect=[events, audit]):
            self.assertFalse(score_run(Path('unused'), trial)['valid'])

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

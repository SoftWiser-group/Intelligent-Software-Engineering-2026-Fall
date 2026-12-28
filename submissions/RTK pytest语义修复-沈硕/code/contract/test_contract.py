import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contract import evaluate_row, invoke


def example(exit=0):
    obs=dict(executable='/venv/bin/python',prefix='/venv',cwd='/repo',argv=['tests'],
             selected=['test_a'],collection=[['test_a','passed']],phases=[['test_a','call','passed']],exit=exit)
    result=dict(exit=exit,error=None,source_unchanged=True,observation=obs)
    return dict(id='fixture',expected_native_exit=exit,arms={a:dict(plain=copy.deepcopy(result),observed=copy.deepcopy(result)) for a in ('native','candidate')})

class GateTests(unittest.TestCase):
    def test_matching_failure_is_successful_contract(self):
        self.assertTrue(evaluate_row(example(2),'candidate')['passed'])
    def test_matching_no_tests_is_successful_contract(self):
        self.assertTrue(evaluate_row(example(5),'candidate')['passed'])
    def test_false_success_is_not_successful_contract(self):
        r=example(2)
        for mode in ('plain','observed'):
            r['arms']['candidate'][mode]['exit']=0
            r['arms']['candidate'][mode]['observation']['exit']=0
        s=evaluate_row(r,'candidate');self.assertFalse(s['passed']);self.assertFalse(s['outcome_match']);self.assertIn('exit',s['mismatches'])
    def test_argv_only_is_separate_from_outcomes(self):
        r=example();r['arms']['candidate']['observed']['observation']['argv']+=['-q']
        s=evaluate_row(r,'candidate');self.assertEqual(s['mismatches'],['argv']);self.assertTrue(s['outcome_match'])
    def test_absent_observation_is_error_even_if_both_absent(self):
        r=example()
        for a in r['arms']:r['arms'][a]['observed']['observation']=None
        s=evaluate_row(r,'candidate');self.assertTrue(s['errors']);self.assertFalse(s['passed'])
    def test_partial_observation_is_error(self):
        r=example();del r['arms']['candidate']['observed']['observation']['phases']
        self.assertTrue(evaluate_row(r,'candidate')['errors'])
    def test_equal_timeouts_are_not_matches(self):
        r=example()
        for a in r['arms']:
            for mode in ('plain','observed'):r['arms'][a][mode].update(exit=None,error='timeout')
        self.assertTrue(evaluate_row(r,'candidate')['errors'])
    def test_observer_changes_exit(self):
        r=example();r['arms']['candidate']['observed']['exit']=2
        self.assertTrue(evaluate_row(r,'candidate')['errors'])
    def test_source_mutation_is_invalid(self):
        r=example();r['arms']['candidate']['plain']['source_unchanged']=False
        self.assertTrue(evaluate_row(r,'candidate')['errors'])
    def test_native_oracle_mismatch_is_invalid(self):
        r=example();r['expected_native_exit']=5
        self.assertTrue(evaluate_row(r,'candidate')['errors'])
    def test_selection_change_is_outcome_mismatch(self):
        r=example();r['arms']['candidate']['observed']['observation']['selected']=[]
        self.assertFalse(evaluate_row(r,'candidate')['outcome_match'])
    def test_timeout_terminates_process_group(self):
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'should-not-exist'
            # Child would survive killing only its shell; group termination must stop it.
            code='import time,pathlib;time.sleep(0.7);pathlib.Path('+repr(str(marker))+').touch()'
            import shlex,time
            r=invoke(['/bin/sh','-c',shlex.join([sys.executable,'-c',code])+' & wait'],d,os.environ.copy(),0.15)
            self.assertEqual(r['error'],'timeout');time.sleep(0.8);self.assertFalse(marker.exists())

if __name__=='__main__':unittest.main()

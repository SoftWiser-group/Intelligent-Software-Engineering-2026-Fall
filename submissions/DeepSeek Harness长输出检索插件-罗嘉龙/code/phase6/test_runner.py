import unittest
from run import provider_failure


class RunnerTests(unittest.TestCase):
    def test_provider_quota_stops_the_batch(self):
        self.assertEqual(provider_failure([{'phase': 'turn_end', 'reason': {'kind': 'error', 'error': {'code': 'QUOTA', 'status': 402}}}]), 'QUOTA')

    def test_tool_error_does_not_masquerade_as_provider_failure(self):
        self.assertIsNone(provider_failure([{'type': 'tool_result', 'isError': True}, {'phase': 'turn_end', 'reason': {'kind': 'completed'}}]))


if __name__ == '__main__':
    unittest.main()

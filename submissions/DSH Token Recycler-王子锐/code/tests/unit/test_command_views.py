"""Command-output contracts, independent of the CLI and the host tool installation."""
import unittest

from dsh_token_recycler.tool_output.handlers import build, directory, git, test_report


class Characters:
    """Count characters so that the same budget tests run with no model or native modules."""
    def text(self, value):
        return len(value)


COUNT = Characters()


class CommandViews(unittest.TestCase):
    def view(self, module, raw, *facts, command='', question='', budget=500):
        result = module.compress(raw, question, budget, COUNT, command=command)
        self.assertIsInstance(result, str)
        self.assertLessEqual(len(result), budget)
        for fact in facts:
            self.assertIn(fact, result)
        return result

    def test_find_glob_and_spaces(self):
        raw = '\n'.join('work/build/' + s for s in ['part_' + str(i) for i in range(140)]) + '\nwork/target/my file.py'
        view = self.view(directory, raw, 'work/target/', 'my file.py', question='target', budget=350)
        self.assertIn('omitted', view)

    def test_query_terms_match_inside_names_and_discount_common_fragments(self):
        rows = [f'cache/batch-{i // 4}/report-{i:04d}.csv' for i in range(80)]
        rows[75] = 'results/agent-river17_K781.csv'
        self.view(directory, '\n'.join(rows), 'agent-river17_K781.csv',
                  question='Which report matches river17?', budget=240)

    def test_tree_keeps_full_ancestry(self):
        raw = 'root\n├── first\n│   └── main.py\n└── second\n    └── main.py\n\n2 directories, 2 files'
        self.view(directory, raw, 'root/first/main.py', 'root/second/main.py', '2 directories, 2 files', command='tree')
        self.assertIsNone(directory.compress('root\n│   └── dangling', '', 256, COUNT))

    def test_glob_keeps_original_order_and_recovery_footer(self):
        footer = '(Showing 3 of 20 paths. Full sorted result stored at: /spill/all.txt.)'
        raw = 'Found 3 files:\na/most-recent.txt\nb/next.txt\na/oldest.txt\n\n' + footer
        view = directory.compress(raw, '', 200, COUNT, tool='glob')
        self.assertEqual(view.splitlines(), ['Found 3 files:', 'a/most-recent.txt', 'b/next.txt', 'a/oldest.txt', footer])
        self.assertIsNone(directory.compress(raw, '', len(footer), COUNT, tool='glob'))

    def test_ls_metadata(self):
        self.view(directory, 'sub:\ntotal 1\n-rw-r--r-- 1 u g 3 Nov 30 09:00 my file',
                  'sub: -rw-r--r-- 1 u g 3 Nov 30 09:00 my file', command='ls -lR')

    def test_git_status_long_and_porcelain(self):
        text = ('On branch main\nChanges to be committed:\n  (use "git restore --staged ..." to unstage)\n'
                '\tmodified:   staged.txt\nChanges not staged for commit:\n\tmodified:   unstaged.txt\n'
                'Untracked files:\n\tname with spaces\n')
        self.view(git, text, 'staged modified:   staged.txt', 'unstaged modified:   unstaged.txt',
                  'untracked name with spaces', command='git status')
        raw = '## main\n' + '\n'.join(f'?? tmp-{i}' for i in range(90)) + '\nUU both.txt\nR  old -> new'
        self.view(git, raw, 'UU both.txt', '## main', 'R  old -> new', command='git status -sb', budget=180)
        self.assertIsNone(git.compress('M  bad\0name', '', 256, COUNT))

    def test_git_log_pairs_commit_with_subject(self):
        raw = 'commit abcdef1\nAuthor: Jane\nDate:   Sun\n\n    repair index\n    body\ncommit f123456\n\n    another change'
        self.view(git, raw, 'commit abcdef1  repair index', 'commit f123456  another change', command='git log')
        self.view(git, 'abcdef1 repair index\n111aaaa initial', 'abcdef1 repair index', command='git log --oneline')
        self.assertIsNone(git.compress('diff --git a/a b/a\n@@ -1 +1 @@', '', 256, COUNT))

    def test_git_keeps_verbose_formats_intact(self):
        raw = 'commit abcdef12345\nAuthor: Worker\n\n    Fix bug\n\nsrc/important.py\n'
        for flag in ('--name-only', '--stat=80', '--numstat', '--name-status', '--pretty=fuller'):
            with self.subTest(flag=flag):
                self.assertIsNone(git.compress(raw, '', 80, COUNT, command='git log ' + flag))

    def test_pytest_jest_vitest_cargo_and_go(self):
        reports = [
            ('pytest', '_____ test_timeout _____\n>       assert ready\nE       AssertionError: E_TIMEOUT\n'
             'tests/a.py:13: AssertionError\nFAILED tests/a.py::test_timeout - E_TIMEOUT\n====== 1 failed, 40 passed in 1.0s =====',
             ['test_timeout', 'E_TIMEOUT', 'tests/a.py:13', '1 failed, 40 passed']),
            ('jest', 'FAIL  src/jobs.test.ts\n  ● jobs › reports timeout\n    Expected: 12\n    Received: 10\n'
             'Test Suites: 1 failed, 39 passed, 40 total', ['src/jobs.test.ts', 'jobs › reports timeout', 'Expected: 12', 'Received: 10']),
            ('vitest', ' FAIL  src/job.test.ts > reports timeout\nAssertionError: timed out\n ❯ src/job.test.ts:21:3\n'
             ' Test Files  1 failed | 10 passed (11)', ['src/job.test.ts', 'reports timeout', 'timed out', ':21:3']),
            ('cargo test', "---- spec::timeout stdout ----\nthread 'spec::timeout' panicked at src/lib.rs:11:4:\n"
             'assertion failed\n  left: 12\n right: 10\ntest result: FAILED. 1 passed; 1 failed;',
             ['spec::timeout', 'src/lib.rs:11:4', 'left: 12', 'right: 10']),
            ('go test', '=== RUN   TestJob\n    job_test.go:32: timeout got 10 want 12\n--- FAIL: TestJob (0.00s)\n'
             'FAIL\texample.org/jobs\t0.030s', ['TestJob', 'job_test.go:32', 'got 10 want 12']),
        ]
        for command, report, facts in reports:
            with self.subTest(command=command):
                raw = '\n'.join(f'ordinary successful item {i}' for i in range(50)) + '\n' + report
                self.view(test_report, raw, *facts, command=command)
        self.assertIsNone(test_report.compress('unknown reporter', '', 80, COUNT))

    def test_test_summary_and_failure_are_both_required(self):
        conflict = 'FAIL  alpha.test.ts\n  ● case id\n    Expected: success\n    Received: failure\nTests: 1 failed, 120 passed'
        self.assertIsNone(test_report.compress(conflict, '', 42, COUNT))
        self.view(test_report, conflict, 'Expected: success', 'Received: failure', '1 failed, 120 passed', budget=160)
        self.assertIsNone(test_report.compress('Unrecognised exception body\n= 1 failed in 1.0s =', '', 30, COUNT))
        self.view(test_report, 'noisy\n' * 80 + '= 99 passed in 1.0s =', '99 passed in 1.0s')

    def test_build_gcc_clang_cargo_eslint_npm(self):
        diagnostics = [
            ('gcc', 'src/a.c:45:9: error: unknown type name foo\n    foo v;\n    ^~~', ['src/a.c:45:9', 'unknown type name foo']),
            ('clang', 'src/a.cpp:2:4: warning: narrowing conversion', ['src/a.cpp:2:4', 'narrowing conversion']),
            ('cargo build', 'error[E0444]: missing item\n --> src/api.rs:12:8\n  |\n12 | broken();', ['E0444', 'src/api.rs:12:8']),
            ('eslint', '/workspace/dev/lint.ts\n  7:10  error  variable unused  no-unused-vars\n'
             '✖ 1 problem (1 error, 0 warnings)', ['/workspace/dev/lint.ts\n  7:10', 'no-unused-vars']),
            ('npm run build', 'src/app.ts(28,5): error TS2322: cannot assign', ['src/app.ts(28,5)', 'TS2322']),
        ]
        for command, diagnostic, facts in diagnostics:
            with self.subTest(command=command):
                raw = 'Compiling dependency\n' * 80 + diagnostic
                self.view(build, raw, *facts, command=command)
        self.assertIsNone(build.compress('custom-build banner only', '', 256, COUNT))


if __name__ == '__main__':
    unittest.main()

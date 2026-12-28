"""Exercise the command line on files and stdin."""

import subprocess
import sys


def run_cli(*arguments, stdin=''):
    return subprocess.run(
        [sys.executable, '-m', 'markdownify', *arguments], input=stdin,
        capture_output=True, text=True,
    )


def test_file_filters_and_heading(tmp_path):
    html = tmp_path / 'input.html'
    html.write_text('<h1><b>Hello</b> <a href="/elsewhere">world</a></h1>', encoding='utf-8')
    assert run_cli('--heading-style', 'atx', '--strip', 'a,b', str(html)).stdout == '# Hello world\n'
    assert run_cli('--heading-style', 'atx', '--strip', 'a', 'b', '--', str(html)).stdout == '# Hello world\n'


def test_stdin_options():
    assert run_cli('--bullets', '-+*', stdin='<ul><li>item</li></ul>').stdout == '- item\n'
    assert run_cli('--no-autolinks', stdin='<a href="https://a.net">https://a.net</a>').stdout == (
        '[https://a.net](https://a.net)\n'
    )
    assert run_cli('--strip-document', 'none', '--bs4-options', '{"features": "html.parser"}',
                   stdin='<p>text</p>').stdout == '\n\ntext\n\n\n'


def test_code_language_callback(tmp_path, monkeypatch):
    module = tmp_path / 'example_languages.py'
    module.write_text('def language(el):\n    return el.get("data-language")\n', encoding='utf-8')
    monkeypatch.setenv('PYTHONPATH', str(tmp_path))
    result = run_cli('--code-language-callback', 'example_languages:language',
                     stdin='<pre data-language="python">print(42)</pre>')
    assert result.returncode == 0, result.stderr
    assert result.stdout == '```python\nprint(42)\n```\n'
    assert run_cli('--code-language-callback', 'invalid').returncode == 2


def test_help_and_errors(tmp_path):
    assert '--table-infer-header' in run_cli('-h').stdout
    assert run_cli('--strip', 'a', '--convert', 'b').returncode == 2
    assert 'positive' in run_cli('--wrap-width', '0').stderr
    missing = run_cli(str(tmp_path / 'missing.html'))
    assert missing.returncode == 2
    assert 'missing.html' in missing.stderr

"""Tests for the markdownify command-line interface."""

import io

import pytest

from markdownify.main import main


def run_main(monkeypatch, capsys, html, argv):
    monkeypatch.setattr('sys.stdin', io.StringIO(html))
    main(argv)
    return capsys.readouterr().out


def test_stdin(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<b>Hello</b> <a href="http://github.com">GitHub</a>', [])
    assert out == '**Hello** [GitHub](http://github.com)\n'


def test_strip(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<b>Hello</b> <a href="http://github.com">GitHub</a>',
                   ['--strip', 'a'])
    assert out == '**Hello** GitHub\n'


def test_strip_comma(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<b>x</b><i>y</i>', ['-s', 'b,i'])
    assert out == 'xy\n'


def test_convert(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<b>Hello</b> <a href="http://github.com">GitHub</a>',
                   ['--convert', 'b'])
    assert out == '**Hello** GitHub\n'


def test_heading_style(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<h1>Title</h1>', ['--heading-style', 'atx'])
    assert out == '# Title\n'


def test_bullets(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<ul><li>a</li></ul>', ['--bullets=-+*'])
    assert out == '- a\n'


def test_no_autolinks(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<a href="https://google.com">https://google.com</a>',
                   ['--no-autolinks'])
    assert out == '[https://google.com](https://google.com)\n'


def test_code_language(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<pre>print("Hello")</pre>', ['--code-language', 'python'])
    assert out == '```python\nprint("Hello")\n```\n'


def test_escape_misc(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '# foo', ['--escape-misc'])
    assert out == '\\# foo\n'


def test_newline_style(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, 'a<br>b', ['--newline-style', 'backslash'])
    assert out == 'a\\\nb\n'


def test_table_infer_header(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<table><tr><td>H</td></tr><tr><td>x</td></tr></table>',
                   ['--table-infer-header'])
    assert out == '| H |\n| --- |\n| x |\n'


def test_strip_document(monkeypatch, capsys):
    out = run_main(monkeypatch, capsys, '<p>Hello</p>', ['--strip-document', 'none'])
    assert out == '\n\nHello\n\n\n'


def test_strip_convert_conflict(monkeypatch, capsys):
    monkeypatch.setattr('sys.stdin', io.StringIO('<b>x</b>'))
    with pytest.raises(SystemExit):
        main(['--strip', 'a', '--convert', 'b'])
import io

import pytest

from markdownify.main import main


def test_cli_stdin(monkeypatch, capsys):
    monkeypatch.setattr('sys.stdin', io.StringIO('<b>Hi</b>'))
    main([])
    assert capsys.readouterr().out == '**Hi**\n'


def test_cli_file(tmp_path, capsys):
    path = tmp_path / 'input.html'
    path.write_text('<b>Hi</b> <a href="http://x.com">x</a>', encoding='utf-8')
    main(['--strip', 'a', str(path)])
    assert capsys.readouterr().out == '**Hi** x\n'


def test_cli_comma_strip(tmp_path, capsys):
    path = tmp_path / 'input.html'
    path.write_text('<b>Hi</b> <a href="http://x.com">x</a>', encoding='utf-8')
    main(['--strip', 'a,b', '--heading-style', 'atx', str(path)])
    assert capsys.readouterr().out == 'Hi x\n'


def test_cli_conflict():
    with pytest.raises(SystemExit):
        main(['-s', 'a', '-c', 'b'])


def test_cli_no_autolinks(monkeypatch, capsys):
    monkeypatch.setattr('sys.stdin', io.StringIO('<a href="http://x.com">http://x.com</a>'))
    main(['--no-autolinks'])
    assert capsys.readouterr().out == '[http://x.com](http://x.com)\n'

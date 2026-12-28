import io
import pytest

from markdownify.main import main


def test_stdin(monkeypatch, capsys):
    monkeypatch.setattr('sys.stdin', io.StringIO('<h1>Title</h1><p>Text</p>'))
    main(['--heading-style', 'atx', '--bs4-options', '{"features":"html.parser"}'])
    assert capsys.readouterr().out == '# Title\n\nText\n'


def test_file(tmp_path, capsys):
    path = tmp_path / 'example.html'
    path.write_text('<ul><li><b><i>é</i></b></li></ul>', encoding='utf-8')
    main(['--bullets', '-+*', '--strip', 'b,i', str(path)])
    assert capsys.readouterr().out == '- é\n'


def test_conflict():
    with pytest.raises(SystemExit) as error:
        main(['--strip', 'b', '--convert', 'i'])
    assert error.value.code == 2

import pytest

from faultlib.cli import main


@pytest.mark.parametrize("argv,expected", [(["mean", "1", "2", "3"], 2.0), (["mean", "4"], 4.0)])
def test_cli_mean(argv, expected):
    assert main(argv) == pytest.approx(expected)


@pytest.mark.parametrize("argv,expected", [(["slug", "Hello World"], "hello-world"), (["slug", "A B"], "a-b")])
def test_cli_slug(argv, expected):
    assert main(argv) == expected


def test_cli_requires_command():
    with pytest.raises(SystemExit):
        main([])

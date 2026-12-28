from src.config.precedence import pick


def test_env_wins():
    assert pick("env", "file") == "env", "file overrode env"

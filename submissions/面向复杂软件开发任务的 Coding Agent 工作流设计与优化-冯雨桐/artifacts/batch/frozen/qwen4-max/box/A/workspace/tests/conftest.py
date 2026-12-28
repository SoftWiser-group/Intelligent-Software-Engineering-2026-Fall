"""Shared fixtures for the Box test suite."""

import pytest


@pytest.fixture
def movie_data():
    return {
        "movies": {
            "Spaceballs": {
                "imdb_stars": 7.1,
                "rating": "PG",
                "length": 96,
                "Director": "Mel Brooks",
            },
            "Robin Hood: Men in Tights": {
                "imdb_stars": 6.7,
                "rating": "PG-13",
                "length": 104,
                "Director": "Mel Brooks",
            },
        }
    }


@pytest.fixture
def test_dict():
    return {
        "key1": "value1",
        "not$valid": "value2",
        "key 3": "value3",
        "class": "value4",
        "5key": "value5",
        "list": [1, 2, 3],
        "nested": {"inner": {"deep": True}},
    }
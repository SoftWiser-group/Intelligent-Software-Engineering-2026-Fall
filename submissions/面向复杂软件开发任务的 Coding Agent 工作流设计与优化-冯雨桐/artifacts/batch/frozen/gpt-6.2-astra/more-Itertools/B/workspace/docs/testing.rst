Testing
=======

Run ``python tools/regress.py`` at the project root for an installed-wheel
regression run. It exercises the README examples, streaming behavior, rank
lookups against itertools, median eviction, and managed-resource cleanup.

The tox configuration covers Python 3.9 through 3.13. For example,
``tox -e py312`` builds the project and runs both unittest and doctest.

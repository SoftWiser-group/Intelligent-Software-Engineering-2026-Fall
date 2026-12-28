Contributing
============

Development setup
-----------------

Create a virtual environment and install the test dependencies::

    python -m venv .venv
    . .venv/bin/activate
    pip install -e ".[test]"

Run tests and package verification before submitting a change::

    python -m pytest -q
    python setup.py test

Style
-----

Keep changes focused, add regression tests for behaviour changes, and preserve
the public ``box`` import surface. Optional format dependencies must remain
optional; importing ``box`` must work with only the standard library.

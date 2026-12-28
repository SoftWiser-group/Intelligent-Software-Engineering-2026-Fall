.PHONY: test docs build

PYTHON ?= python3

test:
	$(PYTHON) -m unittest discover -s tests

docs:
	$(PYTHON) -m sphinx -b html docs docs/_build/html

build:
	$(PYTHON) -m flit build

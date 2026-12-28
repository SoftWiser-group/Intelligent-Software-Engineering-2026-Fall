PYTHON ?= python

.PHONY: test coverage docs dist

test:
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m doctest README.rst
	$(PYTHON) -m examples.chunking_and_windows

coverage:
	$(PYTHON) -m coverage run -m unittest discover -s tests
	$(PYTHON) -m coverage report

docs:
	$(PYTHON) -m sphinx -b html docs docs/_build/html

dist:
	$(PYTHON) -m flit build

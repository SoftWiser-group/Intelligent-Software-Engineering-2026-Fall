PYTHON ?= python
.PHONY: test docs wheel

test:
	$(PYTHON) tools/regress.py

docs:
	$(MAKE) -C docs html

wheel:
	$(PYTHON) -m pip wheel --no-deps --wheel-dir dist .

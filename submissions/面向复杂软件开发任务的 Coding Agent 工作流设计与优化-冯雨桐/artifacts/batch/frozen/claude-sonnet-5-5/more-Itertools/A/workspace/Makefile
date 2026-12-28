.PHONY: test doctest lint docs
test:
	python -m unittest discover -s tests

doctest:
	python -c "import doctest, more_itertools as m, more_itertools.more as a, more_itertools.recipes as b; [doctest.testmod(x, extraglobs=vars(m), raise_on_error=True) for x in (a, b)]"

lint:
	ruff check more_itertools

docs:
	$(MAKE) -C docs html

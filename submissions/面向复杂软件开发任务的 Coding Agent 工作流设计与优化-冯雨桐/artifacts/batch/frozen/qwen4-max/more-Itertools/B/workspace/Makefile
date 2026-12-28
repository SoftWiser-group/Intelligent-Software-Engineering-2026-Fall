.PHONY: install test coverage docs

install:
	python -m pip install .

test:
	python -m unittest discover -s tests -v

coverage:
	python -m coverage run -m unittest discover -s tests
	python -m coverage report -m

docs:
	$(MAKE) -C docs html

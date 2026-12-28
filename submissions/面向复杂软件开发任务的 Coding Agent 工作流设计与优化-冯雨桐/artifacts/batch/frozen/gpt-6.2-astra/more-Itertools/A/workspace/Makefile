.PHONY: test build docs

test:
	python -m unittest discover -s tests
	python -m doctest README.rst

build:
	flit build

docs:
	$(MAKE) -C docs html

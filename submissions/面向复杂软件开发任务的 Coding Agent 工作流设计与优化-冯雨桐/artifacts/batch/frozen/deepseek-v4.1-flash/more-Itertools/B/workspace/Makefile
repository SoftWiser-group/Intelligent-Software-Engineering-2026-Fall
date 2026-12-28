.PHONY: test lint type build

test:
	python -m unittest discover -v

lint:
	ruff check .

type:
	mypy more_itertools

build:
	python -m build

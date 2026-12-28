.PHONY: test install clean docs

test:
	python -m unittest discover -s tests -v

install:
	python -m pip install .

docs:
	$(MAKE) -C docs html

clean:
	rm -rf build dist htmlcov .coverage
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +

=======
Testing
=======

Run the unit tests and the doctests from the project root::

    python -m unittest discover -s tests
    python -m doctest more_itertools/more.py more_itertools/recipes.py

``tox`` runs both for every supported Python version.

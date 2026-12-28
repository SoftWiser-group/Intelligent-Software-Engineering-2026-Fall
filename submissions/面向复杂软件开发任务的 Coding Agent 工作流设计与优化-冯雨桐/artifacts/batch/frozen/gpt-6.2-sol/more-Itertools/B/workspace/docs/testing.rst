Testing
=======

Run the standard-library unit tests from the project root.

.. code-block:: console

   python -m unittest discover -s tests

Tox builds the wheel and runs the tests in environments for Python 3.9 through
3.13. Select one environment with ``tox -e py312`` or run the full matrix with
``tox``. Use ``python -m flit build`` to produce a source distribution and wheel.

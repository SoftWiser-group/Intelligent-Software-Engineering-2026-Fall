Testing
=======

Run ``make test`` from the project directory to execute the unit tests,
README examples, and the chunking and windows script. These checks use
only the Python standard library.

Use ``tox`` to run the checks under installed Python interpreters from
3.9 through 3.13. Use ``make coverage`` with the ``test`` extra to collect
line and branch coverage.

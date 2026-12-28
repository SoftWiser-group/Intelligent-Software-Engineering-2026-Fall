Testing
=======

From the source directory, run ``make test``. The tests use ``unittest``
and exercise one-pass inputs, finite prefixes of infinite streams, strict
validation, and replay after exhaustion. The README examples run as doctests.
Run ``coverage run`` followed by ``coverage report`` for a local coverage
report, or ``tox`` to exercise the supported Python versions.

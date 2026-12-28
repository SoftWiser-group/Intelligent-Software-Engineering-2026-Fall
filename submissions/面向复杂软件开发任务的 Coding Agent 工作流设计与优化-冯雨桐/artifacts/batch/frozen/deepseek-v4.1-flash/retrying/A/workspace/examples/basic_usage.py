"""Small runnable examples for the Retrying library.

Run from the project root with::

    python examples/basic_usage.py
"""

import os
import sys

# Allow the example to run directly from a source checkout as well as after
# the package has been installed.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retrying import RetryError, Retrying, retry


def flaky_service():
    """Fail twice, then succeed."""
    flaky_service.calls += 1
    if flaky_service.calls < 3:
        raise IOError("service is temporarily unavailable")
    return "service response"


flaky_service.calls = 0


@retry(stop_max_attempt_number=3, wait_fixed=10)
def decorated_example():
    return flaky_service()


def class_example():
    attempts = []

    def operation():
        attempts.append(1)
        if len(attempts) < 3:
            return None
        return "available"

    result = Retrying(
        stop_max_attempt_number=3,
        wait_fixed=10,
        retry_on_result=lambda value: value is None,
    ).call(operation)
    return result, len(attempts)


def failure_example():
    @retry(stop_max_attempt_number=2, wait_fixed=0)
    def always_fails():
        raise ValueError("permanent failure")

    try:
        always_fails()
    except RetryError as error:
        print("gave up after {0} attempts".format(
            error.last_attempt.attempt_number
        ))


if __name__ == "__main__":
    print("decorator:", decorated_example())
    print("class API:", class_example())
    failure_example()

# -*- coding: utf-8 -*-
"""Examples for the retry decorator and the Retrying class.

Run from the project root::

    python examples/basic_retry.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retrying import RetryError, Retrying, _retry_if_exception_of_type, retry


def main():
    attempts = {"n": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=0)
    def unreliable_function():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise IOError("transient")
        return "ok"

    assert unreliable_function() == "ok"
    assert attempts["n"] == 3
    print("decorator: succeeded on attempt", attempts["n"])

    # IOError is retried; ValueError propagates immediately.
    seen = {"n": 0}

    @retry(
        stop_max_attempt_number=5,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(IOError),
    )
    def file_operation(kind):
        seen["n"] += 1
        if kind == "io":
            raise IOError("disk")
        raise ValueError("bad")

    try:
        file_operation("value")
    except ValueError:
        print("ValueError propagated after", seen["n"], "call")
    assert seen["n"] == 1

    seen["n"] = 0
    try:
        file_operation("io")
    except IOError as exc:
        print("IOError retried then reraised:", exc)
    assert seen["n"] == 5

    # wrap_exception turns the final failure into RetryError.
    @retry(
        stop_max_attempt_number=2,
        wait_fixed=0,
        retry_on_exception=_retry_if_exception_of_type(ValueError),
        wrap_exception=True,
    )
    def data_processing():
        raise ValueError("nope")

    try:
        data_processing()
    except RetryError as exc:
        original = exc.last_attempt.value[1]
        print("wrapped:", type(exc).__name__, "original:", original)

    # Result policy: retry while the return value is None.
    state = {"n": 0}

    def retry_if_result_none(result):
        return result is None

    @retry(stop_max_attempt_number=4, wait_fixed=0, retry_on_result=retry_if_result_none)
    def api_call():
        state["n"] += 1
        if state["n"] < 3:
            return None
        return {"status": "ready"}

    assert api_call() == {"status": "ready"}
    print("result retry returned on attempt", state["n"])

    # Direct Retrying.call with exponential backoff (wait is 0-multiplier here
    # so the example does not actually sleep).
    def flaky():
        raise IOError("net")

    retrying = Retrying(
        stop_max_attempt_number=3,
        wait_exponential_multiplier=0,
        wait_exponential_max=10000,
        retry_on_exception=_retry_if_exception_of_type(IOError),
    )
    try:
        retrying.call(flaky)
    except IOError:
        print("Retrying.call exhausted IOError retries")

    print("examples ok")


if __name__ == "__main__":
    main()

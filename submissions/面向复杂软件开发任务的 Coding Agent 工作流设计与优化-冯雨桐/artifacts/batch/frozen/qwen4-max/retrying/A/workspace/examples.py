"""Runnable examples demonstrating the retrying library.

Run with: python examples.py
Waits are kept tiny so the script finishes quickly; in real code use
values like wait_fixed=1000 (one second).
"""

from retrying import (
    retry,
    Retrying,
    RetryError,
    Attempt,
    _retry_if_exception_of_type,
    retry_configs_equivalent,
)


def example_basic_decorator():
    print("== @retry decorator ==")
    state = {"n": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=10)
    def unstable():
        state["n"] += 1
        print("  attempt", state["n"])
        if state["n"] < 3:
            raise IOError("transient failure")
        return "success"

    print("  result:", unstable())


def example_bare_decorator():
    print("== bare @retry ==")

    @retry
    def simple():
        return "no configuration needed"

    print("  result:", simple())


def example_exception_filter():
    print("== retry on specific exceptions ==")
    calls = {"io": 0, "value": 0}

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=_retry_if_exception_of_type(IOError))
    def file_operation():
        calls["io"] += 1
        raise IOError("disk hiccup")

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           retry_on_exception=_retry_if_exception_of_type(IOError))
    def wrong_exception():
        calls["value"] += 1
        raise ValueError("not retryable here")

    try:
        file_operation()
    except IOError:
        print("  IOError retried", calls["io"], "times then re-raised")
    try:
        wrong_exception()
    except ValueError:
        print("  ValueError raised immediately after",
              calls["value"], "attempt(s)")


def example_wrap_exception():
    print("== exception wrapping ==")

    @retry(stop_max_attempt_number=2, wait_fixed=1,
           retry_on_exception=(ValueError,), wrap_exception=True)
    def data_processing():
        raise ValueError("bad data")

    try:
        data_processing()
    except RetryError as err:
        print("  wrapped:", err)
        print("  original exception preserved:",
              repr(err.last_attempt.value[1]))


def example_retry_on_result():
    print("== retry on result ==")
    responses = iter([None, None, {"status": "ok"}])

    @retry(retry_on_result=lambda result: result is None,
           stop_max_attempt_number=5, wait_fixed=1)
    def api_call():
        return next(responses)

    print("  result:", api_call())


def example_retrying_class():
    print("== Retrying class with exponential backoff ==")
    r = Retrying(stop_max_attempt_number=5,
                 wait_exponential_multiplier=1,
                 wait_exponential_max=10,
                 retry_on_exception=_retry_if_exception_of_type(IOError))
    state = {"n": 0}

    def unreliable():
        state["n"] += 1
        if state["n"] < 4:
            raise IOError("still failing")
        return "recovered on attempt %d" % state["n"]

    print("  result:", r.call(unreliable))


def example_callbacks():
    print("== before/after callbacks ==")

    @retry(stop_max_attempt_number=3, wait_fixed=1,
           before_attempts=lambda n: print("  starting attempt", n),
           after_attempts=lambda n: print("  finished attempt", n))
    def failing():
        raise IOError("always fails")

    try:
        failing()
    except IOError:
        print("  gave up after 3 attempts")


def example_jitter():
    print("== fixed wait + jitter ==")
    r = Retrying(stop_max_attempt_number=2, wait_fixed=5, wait_jitter_max=5)
    try:
        r.call(lambda: 1 / 0)
    except ZeroDivisionError:
        print("  waited 5ms + random(0..5ms) between the two attempts")


def example_attempt_and_error():
    print("== Attempt / RetryError objects ==")
    ok = Attempt("value", 1, False)
    print("  success attempt:", ok, "-> get():", ok.get())

    bad = Attempt((ValueError, ValueError("test"), None), 3, True)
    err = RetryError(bad)
    print("  retry error:", str(err).splitlines()[0] + "]")
    print("  last attempt number:", err.last_attempt.attempt_number)


def example_config_equivalence():
    print("== configuration equivalence ==")
    a = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    b = Retrying(stop_max_attempt_number=3, wait_fixed=1000)
    c = Retrying(stop_max_attempt_number=5, wait_fixed=1000)
    print("  a == b:", retry_configs_equivalent(a, b))
    print("  a == c:", retry_configs_equivalent(a, c))


if __name__ == "__main__":
    example_basic_decorator()
    example_bare_decorator()
    example_exception_filter()
    example_wrap_exception()
    example_retry_on_result()
    example_retrying_class()
    example_callbacks()
    example_jitter()
    example_attempt_and_error()
    example_config_equivalence()
    print("All examples completed.")

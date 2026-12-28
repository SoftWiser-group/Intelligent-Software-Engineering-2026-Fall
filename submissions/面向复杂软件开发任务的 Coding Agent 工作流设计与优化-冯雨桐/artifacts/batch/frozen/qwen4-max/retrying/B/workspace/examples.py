"""Example code demonstrating the retrying toolkit.

Run with: python examples.py
All examples use wait_fixed=0 (or tiny waits) so the script finishes fast.
"""

from retrying import retry, Retrying, RetryError, Attempt, \
    _retry_if_exception_of_type


def example_basic_decorator():
    """@retry with a max attempt limit and fixed wait."""
    attempts = []

    @retry(stop_max_attempt_number=3, wait_fixed=0)  # use wait_fixed=1000 for 1s
    def unreliable():
        attempts.append(1)
        if len(attempts) < 3:
            raise IOError("transient failure")
        return "success on attempt {0}".format(len(attempts))

    print("basic decorator:", unreliable())


def example_bare_decorator():
    """The bare @retry syntax (no parentheses)."""
    @retry
    def simple():
        return "success"

    print("bare decorator:", simple())


def example_specific_exceptions():
    """Retry only on IOError; a ValueError propagates immediately."""
    @retry(stop_max_attempt_number=3, wait_fixed=0,
           retry_on_exception=_retry_if_exception_of_type(IOError))
    def file_operation(state):
        state.append(1)
        if len(state) < 2:
            raise IOError("disk hiccup")
        return "read ok"

    print("specific exceptions:", file_operation([]))

    @retry(retry_on_exception=_retry_if_exception_of_type(IOError))
    def wrong_error():
        raise ValueError("not retryable")

    try:
        wrong_error()
    except ValueError as e:
        print("non-matching exception raised immediately:", e)


def example_wrapped_exception():
    """wrap_exception=True preserves the original error in RetryError."""
    @retry(stop_max_attempt_number=2, wait_fixed=0,
           retry_on_exception=_retry_if_exception_of_type(ValueError),
           wrap_exception=True)
    def data_processing():
        raise ValueError("bad data")

    try:
        data_processing()
    except RetryError as e:
        print("wrapped:", e)
        print("original error:", e.last_attempt.value[1])


def example_result_verification():
    """Retry while the result is None."""
    responses = iter([None, None, {"data": 42}])

    @retry(stop_max_attempt_number=5, wait_fixed=0,
           retry_on_result=lambda result: result is None)
    def api_call():
        return next(responses)

    print("result verification:", api_call())


def example_retrying_class():
    """Use the Retrying class directly with exponential backoff."""
    retrying = Retrying(
        stop_max_attempt_number=5,
        wait_exponential_multiplier=1,
        wait_exponential_max=10000,
        retry_on_exception=_retry_if_exception_of_type(IOError))

    state = []

    def unreliable_operation():
        state.append(1)
        if len(state) < 4:
            raise IOError("network blip")
        return "connected after {0} attempts".format(len(state))

    print("Retrying.call:", retrying.call(unreliable_operation))


def example_callbacks():
    """before_attempts / after_attempts lifecycle hooks."""
    @retry(stop_max_attempt_number=3, wait_fixed=0,
           before_attempts=lambda n: print("  starting attempt", n),
           after_attempts=lambda n: print("  completed attempt", n))
    def with_hooks():
        return "done"

    print("callbacks:")
    with_hooks()


def example_attempt_objects():
    """Attempt encapsulates values or exceptions uniformly."""
    ok = Attempt("success", 1, False)
    print("attempt value:", ok.get())

    bad = Attempt((ValueError, ValueError("test"), None), 1, True)
    try:
        bad.get(wrap_exception=True)
    except RetryError as e:
        print("attempt wrapped:", e)


if __name__ == "__main__":
    for example in (example_basic_decorator, example_bare_decorator,
                    example_specific_exceptions, example_wrapped_exception,
                    example_result_verification, example_retrying_class,
                    example_callbacks, example_attempt_objects):
        example()

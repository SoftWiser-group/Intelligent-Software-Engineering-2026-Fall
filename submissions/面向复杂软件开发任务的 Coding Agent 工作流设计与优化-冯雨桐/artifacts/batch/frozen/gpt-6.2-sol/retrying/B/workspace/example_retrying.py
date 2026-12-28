"""Run with `python example_retrying.py`."""

from retrying import Retrying, retry


def read_status(responses):
    response = next(responses)
    if isinstance(response, OSError):
        raise response
    return response


@retry(stop_max_attempt_number=3, wait_fixed=1000, retry_on_exception=(IOError,))
def fetch(responses):
    return read_status(responses)


def main():
    print(fetch(iter([OSError("temporary failure"), "ready"])))

    policy = Retrying(
        stop_max_attempt_number=3,
        wait_exponential_multiplier=10,
        wait_exponential_max=50,
        retry_on_result=lambda value: value is None,
    )
    print(policy.call(read_status, iter([None, None, "ready"])))


if __name__ == "__main__":
    main()

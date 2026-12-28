"""Run with python examples.py to see both retry entry points."""

from retrying import Retrying, retry


def decorated_call():
    readings = iter([None, None, 42])

    @retry(stop_max_attempt_number=3, wait_fixed=1000,
           retry_on_result=lambda result: result is None)
    def read_value():
        return next(readings)

    value = read_value()
    print(f"The third reading returned {value}.")


def direct_call():
    responses = iter([OSError("temporarily unavailable"), "ready"])

    def connect():
        response = next(responses)
        if isinstance(response, Exception):
            raise response
        return response

    policy = Retrying(stop_max_attempt_number=3, retry_on_exception=(OSError,),
                      wait_exponential_multiplier=10, wait_exponential_max=100)
    status = policy.call(connect)
    print(f"Connection status after one retry is {status}.")


if __name__ == "__main__":
    decorated_call()
    direct_call()

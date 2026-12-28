"""Two reproducible retry scenarios. Run with python example.py."""

from retrying import Retrying, retry


@retry(stop_max_attempt_number=3, wait_fixed=1000, retry_on_exception=IOError)
def read_record(events):
    event = next(events)
    if isinstance(event, IOError):
        raise event
    return event


def main():
    events = iter([IOError("busy"), IOError("busy"), "record received"])
    print(read_record(events))

    status = iter([None, "ready"])
    poll = Retrying(stop_max_attempt_number=4, retry_on_result=lambda value: value is None,
                    wait_exponential_multiplier=10, wait_exponential_max=100)
    print(poll.call(next, status))


if __name__ == "__main__":
    main()

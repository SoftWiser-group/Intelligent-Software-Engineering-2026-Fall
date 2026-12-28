"""Tiny CLI used by the task description and the public smoke test."""

from .lease import LeaseManager
from .store import LeaseStore


def main(argv=None):
    manager = LeaseManager(LeaseStore())
    owner = (argv or ["alice"])[0]
    return manager.acquire("job", owner)


if __name__ == "__main__":
    print(main())

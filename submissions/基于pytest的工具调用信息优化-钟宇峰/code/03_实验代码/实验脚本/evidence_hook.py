"""Record pytest evidence independently from stdout, outside the agent's workspace."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def append(data):
    with open(os.environ["RECORD"], "a", encoding="utf-8") as stream:
        print(json.dumps(data), file=stream)


def pytest_runtest_logreport(report):
    if report.when != "call" and report.passed:
        return
    event = dict(id=report.nodeid, when=report.when, status=report.outcome)
    if report.failed:
        crash = report.longrepr.reprcrash
        # The failing test can temporarily chdir. Use the path printed by pytest
        # for the final traceback, and check it refers to the recorded crash.
        location = report.longrepr.reprtraceback.reprentries[-1].reprfileloc
        if (not location or location.lineno != crash.lineno
                or Path(location.path).resolve() != Path(crash.path).resolve()):
            raise RuntimeError(f"Inconsistent pytest crash location for {report.nodeid}")
        event.update(loc=f"{location.path}:{crash.lineno}",
                     msg=crash.message.splitlines()[0])
    append(event)


def pytest_sessionfinish(session, exitstatus):
    directory = Path(os.environ["SOURCE_ROOT"]).resolve()
    module = os.environ["TEST_PACKAGE"]
    imported = sys.modules.get(module)
    filename = getattr(imported, "__file__", None)
    origin = Path(filename).resolve() if filename else None
    if origin is None or not origin.is_relative_to(directory):
        raise RuntimeError(f"{module} was not imported from the temporary source tree")
    tested = sys.modules.get(os.environ["TEST_MODULE"])
    filename = getattr(tested, "__file__", None)
    actual = Path(filename).resolve() if filename else None
    source = directory / os.environ["TEST_SOURCE"]
    if actual != source:
        raise RuntimeError(f"Target file {source} was not imported from this test checkout")
    append(dict(package=module, origin=origin.relative_to(directory).as_posix(),
                module=actual.relative_to(directory).as_posix(), sha256=sha256(actual.read_bytes()).hexdigest(),
                collected=session.testscollected, rc=int(exitstatus)))

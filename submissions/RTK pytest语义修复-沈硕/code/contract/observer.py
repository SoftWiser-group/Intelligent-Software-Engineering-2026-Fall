"""Opt-in pytest observer, installed temporarily in an explicitly selected venv."""
import json
import os
import sys
from pathlib import Path

RECORDS = []
COLLECTION = []

def pytest_collectreport(report):
    COLLECTION.append([report.nodeid, report.outcome])

def pytest_runtest_logreport(report):
    RECORDS.append([report.nodeid, report.when, report.outcome])

def pytest_sessionfinish(session, exitstatus):
    record = dict(executable=sys.executable, prefix=sys.prefix,
                  cwd=os.path.realpath(os.getcwd()),
                  argv=list(session.config.invocation_params.args),
                  selected=[x.nodeid for x in session.items],
                  collection=COLLECTION, phases=RECORDS, exit=int(exitstatus))
    Path(os.environ['RTK_CONTRACT_RECORD']).write_text(json.dumps(record, indent=2))

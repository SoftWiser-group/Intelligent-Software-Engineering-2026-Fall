"""Independent count of actual pytest sessions, with no output to the agent."""
import json
from pathlib import Path

def pytest_sessionstart(session):
    with Path('/tmp/pytest-events.jsonl').open('a') as f:
        print(json.dumps(dict(start=True)),file=f)

def pytest_sessionfinish(session,exitstatus):
    stats=getattr(session.config.pluginmanager.getplugin('terminalreporter'),'stats',{})
    with Path('/tmp/pytest-events.jsonl').open('a') as f:
        print(json.dumps(dict(rc=int(exitstatus),passed=len(stats.get('passed',[])),failed=len(stats.get('failed',[])),
                              skipped=len(stats.get('skipped',[])),errors=len(stats.get('error',[])))),file=f)

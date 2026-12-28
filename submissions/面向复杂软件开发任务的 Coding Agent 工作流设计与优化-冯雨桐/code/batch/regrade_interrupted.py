"""Resume unexecuted cases after a memory-intensive more-Itertools test kills pytest."""
import argparse
import json
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import score as grading


def regrade(source, destination, reference):
    inventory = json.loads(reference.read_text())["cases"]
    nodes = [case.removesuffix("#1") for case in inventory]
    if len(nodes) != len(set(nodes)) or any(not case.endswith("#1") for case in inventory):
        raise ValueError("the recovery runner requires unique pytest node IDs")
    execute = grading.execute
    interruptions = []

    def run(cmd, cwd, env, deadline):
        if "pytest" not in cmd:
            return execute(cmd, cwd, env, deadline)
        end = time.monotonic() + deadline
        events = Path(env["SSE_CASES"])
        active = events.with_name("active-case")
        # This observation hook runs alongside the original scoring hook.
        events.with_name("active_case.py").write_text(
            "import os\nfrom pathlib import Path\n"
            "def pytest_runtest_logstart(nodeid, location):\n"
            "    Path(os.environ['SSE_ACTIVE']).write_text(nodeid)\n"
        )
        args = cmd[:cmd.index("tests/test_more.py")] + ["-p", "active_case"]
        tests = cmd[cmd.index("tests/test_more.py"):]
        logs = []
        while tests and time.monotonic() < end:
            active.unlink(missing_ok=True)
            with tempfile.TemporaryFile() as log:
                proc = subprocess.Popen(args + tests, cwd=cwd, env=dict(env, SSE_ACTIVE=str(active)),
                                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                reason = None
                while proc.poll() is None:
                    rss = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(proc.pid)],
                                         capture_output=True, text=True).stdout.strip()
                    if time.monotonic() >= end:
                        reason = "suite timeout"
                    elif rss.isdigit() and int(rss) > 1024 * 1024:
                        reason = "RSS exceeded 1 GiB"
                    if reason:
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        break
                    time.sleep(0.2)
                rc = proc.wait()
                log.seek(0)
                logs.append(log.read().decode(errors="replace"))
            if reason == "suite timeout":
                return 124, "\n".join(logs)
            if rc != -signal.SIGKILL:
                return rc or int(bool(interruptions)), "\n".join(logs)
            node = active.read_text() if active.exists() else None
            if node not in nodes or node in interruptions:
                raise RuntimeError("pytest terminated outside an identifiable test")
            interruptions.append(node)
            logs.append(f"Interrupted {node}: {reason or 'SIGKILL'}")
            finished = {json.loads(line)["id"] for line in events.read_text().splitlines()} if events.exists() else set()
            tests = [n for n in nodes if n + "#1" not in finished and n not in interruptions]
        return (124 if tests else 1), "\n".join(logs)

    with patch.object(grading, "execute", run):
        result = grading.score("more-Itertools", source, destination, inventory)
    (destination / "interrupted-cases.json").write_text(json.dumps(interruptions, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "destination", "reference"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = regrade(args.source, args.destination, args.reference)
    print(result["passed"], "/", result["total"])

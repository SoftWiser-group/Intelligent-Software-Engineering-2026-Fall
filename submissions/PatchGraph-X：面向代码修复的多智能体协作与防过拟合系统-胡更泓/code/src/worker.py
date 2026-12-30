"""Launch short-lived test workers without passing API credentials."""
import os
import subprocess
import sys


def run_worker(directory, script, args, timeout):
    command = [sys.executable, "-I", "-B", "-c", script, *args]
    if sys.platform == "darwin" and os.path.exists("/usr/bin/sandbox-exec"):
        profile = "(version 1)(allow default)(deny network*)(deny file-write*)(deny process-fork)"
        command = ["/usr/bin/sandbox-exec", "-p", profile, *command]
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL") if k in os.environ}
    return subprocess.run(command, cwd=directory, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=timeout)

"""Run the workflow's frozen acceptance suite in a disposable copy of a submission."""
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

from runtime import GRADE_ENV, interpreter_paths, sandbox

IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.egg-info", ".git", "build", "dist", ".venv")


def copy_project(source, dest):
    def exclude(directory, names):
        return set(IGNORE(directory, names)) | {name for name in names if (Path(directory)/name).is_symlink()}
    shutil.copytree(source, dest, ignore=exclude)


def evaluate(source, checks, directory, log_path):
    copy_project(source, directory)
    shutil.copyfile(checks, directory/"acceptance_pilot.py")
    # An explicit config inside the copy keeps discovery inside the permitted directory.
    config = directory/"pilot-pytest.ini"
    config.write_text("[pytest]\n")
    junit = directory/"pilot-acceptance.xml"
    args = sandbox(directory.parent/(directory.name+".sb"), interpreter_paths(), [directory])
    test = subprocess.run(args+[str(GRADE_ENV/"bin/python"), "-B", "-m", "pytest",
        "-q", "--tb=short", "--noconftest", "-p", "no:cacheprovider", "-c", str(config),
        "--rootdir", str(directory), "--junitxml", str(junit), "acceptance_pilot.py"],
        cwd=directory, env={"PATH":"/usr/bin:/bin","TMPDIR":str(directory),
                            "PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1"}, text=True, capture_output=True, timeout=90)
    log = test.stdout + test.stderr
    log_path.write_text(log)
    if test.returncode not in (0,1,2) or not junit.is_file():
        raise RuntimeError("Acceptance runner did not produce a usable result: "+str(log_path))
    cases = list(ET.parse(junit).iter("testcase"))
    if not cases or (test.returncode == 2 and not any(c.get("name") == "acceptance_pilot" for c in cases)):
        raise RuntimeError("Acceptance discovery failed outside the candidate module: "+str(log_path))
    return test.returncode, log[-6500:]

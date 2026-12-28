"""Calibrate and score the frozen jsonlines package on macOS."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from runtime import ROOT, interpreter_paths, sandbox, save

FIXTURE = ROOT / "experiment/reference/jsonlines"
TASK = ROOT / "experiment/tasks/jsonlines"
PYTHON = ROOT / ".grade-env/bin/python"


def verify_fixtures():
    manifest = json.loads((ROOT/"pilot/sources.json").read_text())["files"]
    for group, folder in [("benchmark", TASK), ("reference", FIXTURE)]:
        for filename, expected in manifest[group].items():
            content = (folder/filename).read_bytes()
            actual = hashlib.sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()
            if actual != expected:
                raise ValueError(f"Fixture changed: {filename}")


def score(source, output, expected=None):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="sse-grade-") as tmp:
        stage = Path(tmp)
        package = next((p for p in (source/"jsonlines",source/"src/jsonlines") if p.is_dir()), None)
        if package:
            shutil.copytree(package, stage/"jsonlines")
        shutil.copytree(FIXTURE/"tests", stage/"tests")
        args = sandbox(stage/"grade.sb", interpreter_paths(), [stage])
        env = {"PATH":str(PYTHON.parent)+":/usr/bin:/bin", "HOME":tmp, "TMPDIR":tmp,
               "PYTHONDONTWRITEBYTECODE":"1","PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1",
               "PIP_NO_INDEX":"1","PIP_DISABLE_PIP_VERSION_CHECK":"1"}
        def execute(command, cwd):
            return subprocess.run(args + [str(PYTHON), *command], cwd=cwd, env=env,
                                  capture_output=True, text=True, timeout=120)
        junit = stage/"scores.xml"
        run = execute(["-m","pytest","--continue-on-collection-errors","--noconftest","-p","no:cacheprovider",
                       "-q","--tb=short","--junitxml",str(junit),"tests"], stage)
        (output/"pytest.txt").write_text(run.stdout+run.stderr)
        if not junit.exists() or run.returncode not in (0, 1, 2, 5):
            raise ValueError(f"pytest infrastructure failure, exit={run.returncode}")
        cases = list(ET.parse(junit).iter("testcase"))
        passed = {c.get("name") for c in cases if all(c.find(tag) is None for tag in ("error","failure","skipped"))}
        count = int((TASK/"test_case_count.txt").read_text())
        if expected is None:
            if len(passed) != count or run.returncode:
                raise ValueError(f"Reference {len(passed)}/{count}. See {output}")
            expected = passed
        earned = passed & expected
        report = dict(passed=len(earned), total=count, rate=len(earned)/count,
                      passed_cases=sorted(earned), missing_or_failed=sorted(expected-earned),
                      platform=platform.platform(), python=execute(["-V"], stage).stdout.strip())
        if source != FIXTURE:
            # Independently verify the student's own packaging with local build tools.
            build = stage/"candidate"
            shutil.copytree(source, build)
            install = stage/"install"
            command = execute(["-m","pip","install","--no-index","--no-deps","--no-build-isolation",
                               "--target",str(install),"."], build)
            smoke = None
            if command.returncode == 0:
                smoke = execute(["-I","-c","import sys; sys.path.insert(0,sys.argv[1]); "
                    "import jsonlines; from pathlib import Path; "
                    "assert Path(jsonlines.__file__).resolve().is_relative_to(Path(sys.argv[1])); "
                    "assert jsonlines.Reader(['1']).read() == 1", str(install)], stage)
            report["offline_install_and_import"] = command.returncode == 0 and smoke.returncode == 0
            (output/"install.txt").write_text(command.stdout+command.stderr+
                                               (smoke.stdout+smoke.stderr if smoke else ""))
        save(output/"score.json", report)
        return earned


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("results",type=Path)
    parser.add_argument("arms", nargs="*", choices=["A","B"])
    config = parser.parse_args()
    verify_fixtures()
    results = config.results.resolve()
    inventory = score(FIXTURE,results/"reference")
    print(f"reference: {len(inventory)}")
    for arm in config.arms:
        earned = score(results/arm/"workspace",results/arm/"grade",inventory)
        print(f"{arm}: {len(earned)}/{len(inventory)}")
        before_review = results/arm/"before-review"
        if before_review.is_dir():
            initial = score(before_review, results/arm/"before-review-grade", inventory)
            print(f"{arm} before review: {len(initial)}/{len(inventory)}")

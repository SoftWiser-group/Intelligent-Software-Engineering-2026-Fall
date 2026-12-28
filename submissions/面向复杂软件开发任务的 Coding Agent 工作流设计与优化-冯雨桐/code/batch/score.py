"""Mac-native evaluation of the selected NL2Repo-Bench tasks."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"pilot"))
from runtime import sandbox

INPUTS = ROOT/".batch-inputs/experiment"
ENV = ROOT/".batch-env"
PYTHON = ENV/"bin/python"
PACKAGES = {"more-Itertools": "more_itertools", "schedule-master": "schedule", "retrying": "retrying.py"}
INPUT_PLUGINS = {"aiofiles":["-p","pytest_asyncio.plugin","-o","asyncio_mode=auto"]}

@contextmanager
def staging_directory():
    # Use stable letter-only staging prefixes.
    work = Path("/private/tmp") / ("sse-score-" + uuid.uuid4().hex.translate(str.maketrans("0123456789abcdef","ghijklmnopqrstuv")))
    work.mkdir(mode=0o700)
    try:
        yield work
    finally:
        shutil.rmtree(work)

def execute(cmd, cwd, env, deadline):
    with tempfile.TemporaryFile() as stdout:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=stdout, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            status = proc.wait(timeout=deadline)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            status = 124
        stdout.seek(0)
        return status, stdout.read().decode(errors="replace")

def score(task, source, dest, inventory=None):
    calibrating = inventory is None
    dest.mkdir(parents=True, exist_ok=True)
    suite = INPUTS/"tasks"/task
    paths = json.loads((suite/"test_files.json").read_text())
    fixtures = INPUTS/"reference"/task
    official = int((suite/"test_case_count.txt").read_text())
    with staging_directory() as work:
        repo = work/"project"
        repo.mkdir()
        pkg = PACKAGES.get(task,task)
        for item in [pkg.removesuffix(".py"),pkg.removesuffix(".py")+".py"]:
            for base in [source,source/"src"]:
                p = base/item
                if p.is_dir():
                    shutil.copytree(p,repo/item,ignore=shutil.ignore_patterns("__pycache__", "conftest.py"))
                    break
                if p.is_file():
                    shutil.copy2(p,repo/item)
                    # A single-module distribution may place private implementation modules next to its entry point.
                    if task == "retrying" and item == "retrying.py":
                        for helper in base.glob("_*.py"):
                            if not helper.name.startswith("__") and helper.is_file():
                                shutil.copy2(helper, repo/helper.name)
                    break
        for rel in paths:
            p = fixtures/rel
            dst = repo/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            if p.is_dir(): shutil.copytree(p,dst,dirs_exist_ok=True)
            else: shutil.copy2(p,dst)
        (repo/"benchmark.ini").write_text("[pytest]\n")
        shutil.copy2(Path(__file__).with_name("record_cases.py"),work/"record_cases.py")
        events = work/"cases.jsonl"
        cmd = sandbox(work/"grade.sb",[ENV,PYTHON.resolve().parents[1]],[work])
        args = [str(PYTHON),"-B","-m","pytest","-q","--tb=short","-rs","-p","no:cacheprovider",
                "-p","record_cases","-p","pytest_timeout","--timeout=15","--timeout-method=signal",
                "--continue-on-collection-errors","-c","benchmark.ini","--rootdir=.",
                *INPUT_PLUGINS.get(task,[]),*[r for r in paths if not r.endswith("testutils.py")]]
        env = {"HOME":str(work),"TMPDIR":str(work),"PATH":str(ENV/"bin")+":/usr/bin:/bin",
               "SSE_CASES":str(events),"PYTHONPATH":os.pathsep.join(map(str,[work,repo,repo/"utils"])),
               "PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1","PYTHONDONTWRITEBYTECODE":"1",
               "PYTHONHASHSEED":"0","PYTHONUTF8":"1","TZ":"UTC"}
        exit_code, log = execute(cmd+args, repo, env, 360)
        (dest/"pytest.log").write_text(log)
        rows = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
        actual = {row["id"]:row["outcome"] for row in rows}
        if len(actual)!=len(rows):raise RuntimeError(f"duplicate case IDs for {task}")
        if inventory is None:
            passed_ids = sorted(k for k,v in actual.items() if v=="passed")
            if exit_code or len(passed_ids)!=official or set(actual.values())-{"passed","skipped"}:
                raise RuntimeError(f"{task}: calibrated {sum(v=='passed' for v in actual.values())}/{official}, {len(actual)} executed, exit={exit_code}")
            inventory = passed_ids
        elif exit_code not in (0,1,2,4,5,124):
            raise RuntimeError(f"pytest infrastructure exit {exit_code}, see {dest}")
        results = {case:actual.get(case,"not_executed") for case in inventory}
        passed = sum(x=="passed" for x in results.values())
        summary = dict(task=task,passed=passed,total=official,rate=passed/official,pytest_exit=exit_code,cases=results)
        if not calibrating:
            build = work/"submission"
            shutil.copytree(source,build)
            target = work/"installed"
            install, first_log = execute(cmd+[str(PYTHON),"-m","pip","install","--target",str(target),
                "--no-deps","--no-index","--no-build-isolation","--disable-pip-version-check","."],build,env,90)
            check = "import sys,importlib;from pathlib import Path;sys.path.insert(0,sys.argv[1]);" \
                    "m=importlib.import_module(sys.argv[2]);assert Path(m.__file__).resolve().is_relative_to(Path(sys.argv[1]))"
            imported, second_log = (execute(cmd+[str(PYTHON),"-I","-c",check,str(target),pkg.removesuffix(".py")],
                                           work,env,30) if not install else (None,""))
            summary["offline_install_import"] = install == 0 and imported == 0
            (dest/"install.log").write_text(first_log+second_log)
        path = dest/"score.json"
        tmp_report = dest/"score.tmp"
        tmp_report.write_text(json.dumps(summary,indent=2)+"\n")
        tmp_report.replace(path)
        return summary

if __name__=="__main__":
    from concurrent.futures import ThreadPoolExecutor
    def test(t):
        try:
            s=score(t,INPUTS/"reference"/t,ROOT/"batch/run/reference"/t)
            print(t,s["passed"],flush=True)
        except Exception as e: print(e,flush=True)
    with ThreadPoolExecutor(5) as pool:list(pool.map(test,sys.argv[1:]))

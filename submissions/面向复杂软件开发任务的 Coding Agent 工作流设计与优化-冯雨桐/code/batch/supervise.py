"""Run a one-shot, restartable two-worker DSH experiment and publish local results."""
import csv
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from score import ROOT, INPUTS, score
from acceptance import copy_project
from runtime import MODEL

OUT = ROOT/"batch/run"
KEY = ROOT/".gateway-key"
TASKS = json.loads((ROOT/"batch/tasks.json").read_text())
LOCK = threading.RLock()
STATE = {}
STOP = threading.Event()
ZONE = ZoneInfo("Asia/Shanghai")


def now():
    return datetime.now(ZONE).isoformat(timespec="seconds")


def write(path, text):
    temp = path.with_suffix(path.suffix+".tmp")
    temp.write_text(text)
    temp.replace(path)


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError,json.JSONDecodeError):
        return default


def status():
    with LOCK:
        rows = []
        scores = []
        pending = 0
        for task in TASKS:
            name = task["task"]
            cells = []
            for arm in ("A","B"):
                folder = OUT/name/arm
                grade = read(folder/"grade/score.json")
                record = STATE.get(f"{name}/{arm}",{})
                if grade:
                    cells.append(f'{grade["passed"]}/{grade["total"]} · {record.get("generation","已冻结")}')
                    scores.append((name,arm,grade["passed"],grade["total"],grade["rate"],grade.get("offline_install_import"),record.get("generation","")))
                else:
                    pending += 1
                    cell = record.get("phase","排队")
                    if cell == "生成中":
                        artifact = Path(record["output"])
                        ledger = read(artifact/"requests.json",[])
                        cell += f' · {len(ledger)} 次模型请求'
                    cells.append(cell)
            rows.append(f'| {name} | {task["level"]} | {cells[0]} | {cells[1]} |')
        write(OUT/"state.json",json.dumps(STATE,indent=2,ensure_ascii=False))
        with (OUT/"scores.csv.tmp").open("w") as f:
            writer = csv.writer(f)
            writer.writerow(["task","arm","passed","total","rate","offline_install_import","generation"])
            writer.writerows(scores)
        (OUT/"scores.csv.tmp").replace(OUT/"scores.csv")
        header = f'# {MODEL} · Mac 原生 A/B 实验\n\n更新于 {now()}。已完成评分 **{len(TASKS)*2-pending}/{len(TASKS)*2}**。\n\n'
        table = '| 题目 | 难度 | A 自主开发 | B 分阶段开发 |\n|---|---|---|---|\n'
        footer = '\n每个分数对应独立空工作区生成的提交与固定的参考测试。生成提前停止或额度耗尽会单独标记。\n'
        if not pending:
            rates = {a:sum(r[4] for r in scores if r[1]==a)/len(TASKS) for a in "AB"}
            footer += f'\n逐题等权平均：A {rates["A"]:.2%}，B {rates["B"]:.2%}，差值 {(rates["B"]-rates["A"])*100:+.2f} 个百分点。\n'
        write(OUT/"STATUS.md",header+table+"\n".join(rows)+"\n"+footer)


def mark(job, **fields):
    with LOCK:
        STATE.setdefault(job,{}).update(fields,updated=now())
        status()


def tick():
    while not STOP.wait(20):
        status()


def run_arm(task, arm):
    name = task["task"]
    job = name+"/"+arm
    directory = OUT/job
    directory.mkdir(parents=True,exist_ok=True)
    if (directory/"grade/score.json").exists():
        return
    inventory = read(OUT/"reference"/name/"score.json")["cases"]
    chosen = None
    for attempt in (1,2):
        output = directory/f"attempt-{attempt}"
        marker = directory/f"attempt-{attempt}-scratch.json"
        old = read(marker)
        if old:
            scratch = Path(old["scratch"])
            pid = old.get("pid")
            while pid:
                command = subprocess.run(["/bin/ps","-p",str(pid),"-o","command="],
                                         capture_output=True,text=True).stdout
                if str(output) not in command or str(ROOT/"pilot/workflow.py") not in command:
                    break
                if time.time()-old.get("start_time",0) > 36*60:
                    try: os.killpg(pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    break
                time.sleep(10)
            if not (output/"workspace").is_dir() and (scratch/"workspace").is_dir():
                copy_project(scratch/"workspace",output/"workspace")
            # When launchd recovers an interrupted job, continue from a fully frozen
            # submission if it exists. Never compare retries by their test score.
            if (output/"run.json").is_file():
                chosen = output
                break
            if (output/"stages.json").is_file() and (output/"workspace").is_dir() and any((output/"workspace").iterdir()):
                chosen = output
                break
            continue
        scratch = Path(tempfile.mkdtemp(dir="/private/tmp",prefix="sse-batch-agent-"))
        write(marker,json.dumps({"scratch":str(scratch),"started":now()}))
        mark(job,phase="生成中",output=str(output),attempt=attempt)
        log = directory/f"generation-{attempt}.log"
        env = {"PATH":"/usr/bin:/bin","HOME":str(Path.home()),"SSE_BATCH_TASK":name,"SSE_MODEL":MODEL,
               "SSE_BATCH_SCRATCH":str(scratch),"SSE_API_KEY":KEY.read_text().strip(),
               "PYTHONUNBUFFERED":"1"}
        with log.open("w") as f:
            proc = subprocess.Popen([sys.executable,str(ROOT/"pilot/workflow.py"),arm,str(output)],
                                    env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            write(marker,json.dumps({"scratch":str(scratch),"pid":proc.pid,"start_time":time.time(),"started":now()}))
            try:
                code = proc.wait(timeout=36*60)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
                code = 124
        if not (output/"workspace").is_dir() and (scratch/"workspace").is_dir():
            output.mkdir(exist_ok=True)
            copy_project(scratch/"workspace",output/"workspace")
        shutil.rmtree(scratch,ignore_errors=True)
        ledger = read(output/"requests.json",[])
        successful = any(r.get("status")==200 for r in ledger)
        write(directory/f"attempt-{attempt}-exit.json",json.dumps({"code":code,"ended":now()}))
        if (output/"run.json").is_file() or successful:
            chosen = output
            break
        if attempt==1:
            mark(job,phase="网关或启动故障，等待重试")
            time.sleep(30)
    if not chosen or not (chosen/"workspace").is_dir():
        raise RuntimeError("生成环境未产生可评分运行，详见 generation 日志")
    run = read(chosen/"run.json",{})
    stages = read(chosen/"stages.json",[])
    clipped = any(s.get("limited_handoff") or s.get("finish") not in ("completed",None) for s in stages)
    label = ("阶段受限" if clipped else "完成") if run else "提前停止，按落盘代码评分"
    mark(job,phase="Mac 评分中",generation=label,submission=str(chosen/"workspace"))
    if not (directory/"workspace").exists():
        (directory/"workspace").symlink_to(chosen.name+"/workspace",target_is_directory=True)
    score(name,chosen/"workspace",directory/"grade",inventory)
    mark(job,phase="已评分")


def work(task,arm):
    try:
        run_arm(task,arm)
    except Exception:
        log = OUT/task["task"]/arm/"error.log"
        log.parent.mkdir(parents=True,exist_ok=True)
        log.write_text(traceback.format_exc())
        mark(task["task"]+"/"+arm,phase="运行异常，详见 error.log")


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    guard = (OUT/"supervisor.lock").open("w")
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (OUT/"done.json").exists():return
    for task in TASKS:
        name = task["task"]
        reference = OUT/"reference"/name
        if not (reference/"score.json").is_file():
            score(name, INPUTS/"reference"/name, reference)
    STATE.update(read(OUT/"state.json",{}))
    status()
    thread = threading.Thread(target=tick,daemon=True)
    thread.start()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for task in TASKS:
                jobs = [pool.submit(work,task,arm) for arm in ("A","B")]
                for job in jobs:job.result()
        # Reattempt scoring/infrastructure failures once after independent jobs.
        for task in TASKS:
            for arm in ("A","B"):
                if not (OUT/task["task"]/arm/"grade/score.json").exists():work(task,arm)
    finally:
        STOP.set()
        thread.join()
        status()
    complete = all((OUT/t["task"]/a/"grade/score.json").exists() for t in TASKS for a in "AB")
    write(OUT/("done.json" if complete else "incomplete.json"),json.dumps({"finished":now(),"complete":complete}))
    if complete:KEY.unlink(missing_ok=True)


if __name__=="__main__":
    main()

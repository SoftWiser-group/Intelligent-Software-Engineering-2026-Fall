"""Evaluate generated code, specifications, and proofs."""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path

from codegen import evaluate_code
from contracts import parse_plain_contract
from verification import check, procedures, proof_program, spec_program, translate

DATA = Path(__file__).parent / "data"
IDS = sorted((p.name for p in DATA.glob("lc*")), key=lambda k: int(k[2:]))


def load(name):
    folder = DATA / name
    task = json.loads((folder / "task.json").read_text())
    task["code"] = (folder / "program.c").read_text()
    task["spec"] = parse_plain_contract((folder / "contract.txt").read_text())
    task["entry"] = task["spec"].entry_function
    task["template"] = translate(task, {})
    return task


def prompt(task, mode, previous=None):
    text = task["problem"] + "\nC interface: " + task["signature"] + "\n"
    if mode == "code":
        return (
            text
            + "Return only the C11 function implementation. Set output sizes for array results."
        )
    if mode == "spec":
        inputs, outputs = procedures(task["template"])[task["entry"]]
        library = [
            s.split("{")[0].rstrip("; ")
            for s in task["spec"].definitions
            if s.startswith("function ")
        ]
        return (
            text
            + f"Boogie input: {inputs}\nBoogie output: {outputs}\nAvailable symbols: {library}\n"
            + (
                'Give the complete functional specification as JSON {"requires": [...], "ensures": [...]}. '
                "Each string is one Boogie formula without a semicolon. Use only inputs in requires. "
                "Describe the entire legal domain, including bounds, and observable outputs only."
            )
        )
    text += task["code"] + "\nFrozen Boogie program and contract:\n" + task["template"]
    if set(procedures(task["template"])) == {task["entry"]}:
        text += (
            '\nReturn {"assertions": [...]} with auxiliary Boogie formulas checked immediately before return. '
            "Each formula is one string without a semicolon. Use inputs, local variables and result."
        )
    else:
        text += (
            "\nReturn a JSON object keyed by extracted loop procedure names only. Each value may contain "
            '"requires", "ensures", and "invariants" as lists of Boogie formulas without semicolons. '
            "Use in_ parameters in requires, inputs and returned values in ensures, and local names in invariants."
        )
    text += " Prove the fixed entry contract. Do not add axioms, change code, or edit the entry contract."
    if previous is not None:
        text += (
            "\nRevise the previous proof using the diagnostic and sliced states. Return the entire replacement.\n"
            + json.dumps(previous, ensure_ascii=False)
        )
    return text


def complete(text):
    url = os.getenv("BASE_URL", "").rstrip("/")
    model = os.getenv("MODEL", "")
    key = os.getenv("API_KEY", "")
    if not all([url, model, key]):
        raise ValueError("Set BASE_URL, MODEL and API_KEY in the environment.")
    body = {"model": model, "messages": [{"role": "user", "content": text}]}
    request = urllib.request.Request(
        url + "/chat/completions",
        json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        answer = json.load(response)["choices"][0]["message"]["content"].strip()
    block = re.fullmatch(r"```(?:c|json)?\s*\n(.*?)\n```", answer, re.S | re.I)
    return block.group(1) if block else answer


def grade(task, mode, answer, limit):
    try:
        if mode == "code":
            return evaluate_code(task, answer)
        candidate = json.loads(answer)
        source = (
            spec_program(task, candidate)
            if mode == "spec"
            else proof_program(task, candidate)
        )
        return check(source, limit)
    except ValueError as error:
        return False, {"message": str(error)}


def trials(task, mode, budget, limit):
    previous = None
    rows = []
    for attempt in range(1, budget + 1):
        answer = complete(prompt(task, mode, previous))
        passed, feedback = grade(task, mode, answer, limit)
        rows.append(
            dict(attempt=attempt, answer=answer, passed=passed, feedback=feedback)
        )
        if mode == "repair":
            if passed:
                break
            previous = {"candidate": answer, "feedback": feedback}
    return rows


def summarize(records, mode, budget):
    scores = {"tasks": len(records)}
    for k in range(1, budget + 1):
        scores[f"Success@{k}"] = sum(
            any(row["passed"] for row in rows[:k]) for rows in records.values()
        ) / len(records)
        if mode != "repair":
            if any(len(rows) != budget for rows in records.values()):
                raise ValueError("Incomplete independent samples")
            scores[f"Pass@{k}"] = sum(
                1
                - math.comb(budget - sum(r["passed"] for r in rows), k)
                / math.comb(budget, k)
                for rows in records.values()
            ) / len(records)
    return scores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=["code", "spec", "proof", "repair", "standalone"]
    )
    parser.add_argument("ids", choices=IDS + ["all"], nargs="+")
    parser.add_argument("--budget", type=int, default=5)
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--output", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--preview", action="store_true")
    action.add_argument("--candidate", type=Path)
    action.add_argument("--run", action="store_true")
    args = parser.parse_args()
    ids = IDS if "all" in args.ids else list(dict.fromkeys(args.ids))
    if args.budget < 1 or args.limit < 1:
        parser.error("Budget and time limit must be positive")
    if args.candidate and (len(ids) != 1 or args.mode == "standalone"):
        parser.error("Choose a single generation task for a candidate")
    if not args.preview and args.mode == "code":
        check_docker_image()
    if (
        not args.preview
        and args.mode != "code"
        and not all(shutil.which(t) for t in ["boogie", "z3"])
    ):
        parser.error("Add boogie and z3 to PATH")
    if args.run:
        if not args.output:
            parser.error("Choose a new --output directory")
        if args.mode != "standalone" and not all(
            os.getenv(k, "").strip() for k in ["MODEL", "BASE_URL", "API_KEY"]
        ):
            parser.error("Set BASE_URL, MODEL and API_KEY in the environment.")
        args.output.mkdir(parents=True, exist_ok=False)
    records = {}
    for name in ids:
        task = load(name)
        if args.mode == "standalone":
            original = (DATA / name / "answer.bpl").read_text()
            if args.preview:
                print(original)
                continue
            passed, feedback = check(original, args.limit, standalone=True)
            rows = [dict(passed=passed, feedback=feedback)]
        elif args.preview:
            print(prompt(task, args.mode))
            continue
        elif args.candidate:
            passed, feedback = grade(
                task, args.mode, args.candidate.read_text(), args.limit
            )
            print(json.dumps({"passed": passed, "feedback": feedback}, indent=2))
            return 0 if passed else 1
        else:
            rows = trials(task, args.mode, args.budget, args.limit)
        records[name] = rows
        (args.output / f"{name}.json").write_text(
            json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
        )
    if args.run:
        summary = (
            summarize(records, args.mode, args.budget)
            if args.mode != "standalone"
            else {
                "tasks": len(ids),
                "verified": sum(v[0]["passed"] for v in records.values()),
            }
        )
        summary.update(mode=args.mode, time_limit=args.limit)
        (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(summary)
        if args.mode == "standalone" and summary["verified"] != len(ids):
            return 1
    return 0


def check_docker_image():
    subprocess.run(
        ["docker", "image", "inspect", "gcc:14"], check=True, stdout=subprocess.DEVNULL
    )


if __name__ == "__main__":
    raise SystemExit(main())

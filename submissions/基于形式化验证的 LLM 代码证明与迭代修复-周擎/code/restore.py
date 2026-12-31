"""Rebuild Boogie programs from C code and proof annotations."""

import argparse
import json
from pathlib import Path

from evaluate import DATA, IDS, load
from verification import translate

MANUAL_IDS = [name for name in IDS if (DATA / name / "manual.json").is_file()]


def restore(name, root):
    task = load(name)
    task["code"] = (root / name / "program.c").read_text()
    record = json.loads((DATA / name / "manual.json").read_text())
    proof = record["proof"]
    predicates = record["predicates"]
    fixed = task["spec"].fixed_contract
    entry = fixed[task["entry"]]
    aliases = {item["source_clause"]: item["entry_call"] for item in predicates}
    entry["requires"] = [aliases.get(c, c) for c in entry["requires"]]
    fixed["global"].extend(p["definition"] for p in predicates)
    fixed["global"].extend(proof.pop("global", []))
    fixed["__cora_proof_predicates"] = predicates
    return translate(task, {**fixed, **proof})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=MANUAL_IDS)
    args = parser.parse_args()
    print(restore(args.name, args.root))


if __name__ == "__main__":
    main()

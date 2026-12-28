"""从原始分数表复算 PPT 六题统计。"""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ["retrying", "markdownify", "schedule-master", "box", "dbutils", "more-Itertools"]
MODELS = ["claude-opus-5-5", "gpt-6.2-astra", "deepseek-v4.1-flash", "gpt-6.2-sol", "qwen4-max"]
MAIN_MODELS = ["gpt-6.2-sol", "gpt-6.2-astra", "deepseek-v4.1-flash"]


def summarize(out):
    with (ROOT / "artifacts/batch/scores.csv").open(newline="") as stream:
        all_rows = list(csv.DictReader(stream))
    keyed = {(r["model"], r["task"], r["arm"]): r for r in all_rows}
    if len(keyed) != len(all_rows):
        raise ValueError("Duplicate model/task/arm rows")
    selected, summary = [], []
    for model in MODELS:
        rates = {"A": [], "B": []}
        wins = ties = losses = 0
        for task in TASKS:
            pair = {}
            for arm in ("A", "B"):
                row = keyed[(model, task, arm)]
                numerator, denominator = int(row["passed"]), int(row["total"])
                score_path = ROOT / "artifacts/batch/frozen" / model / task / arm / "score.json"
                frozen = json.loads(score_path.read_text())
                if (frozen["passed"], frozen["total"]) != (numerator, denominator):
                    raise ValueError(f"Score mismatch: {model}/{task}/{arm}")
                if sum(v == "passed" for v in frozen["cases"].values()) != numerator:
                    raise ValueError(f"Case count mismatch: {model}/{task}/{arm}")
                pair[arm] = Fraction(numerator, denominator)
                rates[arm].append(pair[arm])
                selected.append(row)
            wins += pair["B"] > pair["A"]
            ties += pair["B"] == pair["A"]
            losses += pair["B"] < pair["A"]
        a, b = (sum(rates[arm]) / len(TASKS) * 100 for arm in ("A", "B"))
        summary.append(dict(model=model, tasks=len(TASKS), A_percent=float(a), B_percent=float(b),
                            delta_pp=float(b - a), B_wins=wins, ties=ties, A_wins=losses))
    main = [row for row in summary if row["model"] in MAIN_MODELS]
    overall = dict(models=MAIN_MODELS, tasks=TASKS, pairs=18,
                   A_percent=sum(r["A_percent"] for r in main) / 3,
                   B_percent=sum(r["B_percent"] for r in main) / 3,
                   delta_pp=sum(r["delta_pp"] for r in main) / 3,
                   B_wins=sum(r["B_wins"] for r in main), ties=sum(r["ties"] for r in main),
                   A_wins=sum(r["A_wins"] for r in main))
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in [("ppt-selected-scores.csv", selected), ("ppt-model-summary.csv", summary)]:
        with (out / name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (out / "ppt-main-summary.json").write_text(json.dumps(overall, indent=2) + "\n")
    for r in summary:
        print(f"{r['model']}: A={r['A_percent']:.2f}%, B={r['B_percent']:.2f}%, delta={r['delta_pp']:+.2f} pp")
    print(f"Main subset: A={overall['A_percent']:.2f}%, B={overall['B_percent']:.2f}%, "
          f"delta={overall['delta_pp']:+.2f} pp; B wins/ties/A wins="
          f"{overall['B_wins']}/{overall['ties']}/{overall['A_wins']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts/recomputed")
    summarize(parser.parse_args().out)

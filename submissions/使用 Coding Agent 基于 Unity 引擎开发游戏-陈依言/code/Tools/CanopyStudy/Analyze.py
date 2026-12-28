"""Summarize raw frame measurements from one or more independent canopy-study Players."""
import argparse
import csv
import itertools
from pathlib import Path
from statistics import mean, median

STYLES = ("Original", "Spec", "Vibe")
VIEWS = ("Close", "Farm")


def read_blocks(folder):
    with (folder / "canopy-frames.csv").open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))
    blocks = {}
    for row in rows:
        key = (row["view"], int(row["round"]), row["variant"])
        blocks.setdefault(key, []).append(row)

    expected = set(itertools.product(VIEWS, range(1, 7), STYLES))
    if set(blocks) != expected:
        raise ValueError(f"{folder}: missing or unexpected view / round / variant")
    means = {}
    for key, values in blocks.items():
        if len(values) != 48 or sorted(int(row["frame"]) for row in values) != list(range(1, 49)):
            raise ValueError(f"{folder} {key}: incomplete frame block")
        wall = [float(row["wall_ms"]) for row in values]
        valid = [row for row in values if float(row["gpu_ms"]) > 0]
        stamps = {int(row["gpu_timestamp"]) for row in valid}
        if len(valid) < 24 or 0 in stamps or len(stamps) != len(valid) or min(wall) <= 0:
            raise ValueError(f"{folder} {key}: invalid timings")
        positions = {int(row["order"]) for row in values}
        if len(positions) != 1:
            raise ValueError(f"{folder} {key}: order changed inside block")
        means[key] = (mean(wall), mean(float(row["gpu_ms"]) for row in valid),
                      len(valid), positions.pop())
    for view in VIEWS:
        orderings = set()
        for round_number in range(1, 7):
            order = tuple(means[view, round_number, style][3] for style in STYLES)
            orderings.add(order)
        if orderings != set(itertools.permutations(range(1, 4))):
            raise ValueError(f"{folder} {view}: expected all six counterbalanced orders")
    return means


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def summarize(folders, output):
    pairs = []
    summaries = []
    for folder in folders:
        blocks = read_blocks(folder)
        for view in VIEWS:
            for left, right in itertools.combinations(STYLES, 2):
                deltas = {"wall": [], "gpu": []}
                for rnd in range(1, 7):
                    wall_a, gpu_a, n_a, pos_a = blocks[view, rnd, left]
                    wall_b, gpu_b, n_b, pos_b = blocks[view, rnd, right]
                    row = dict(run=folder.name, view=view, round=rnd, left=left, right=right,
                               order_left=pos_a, order_right=pos_b, gpu_samples_left=n_a, gpu_samples_right=n_b)
                    for name, a, b in (("wall", wall_a, wall_b), ("gpu", gpu_a, gpu_b)):
                        row.update({name + "_left_ms": f"{a:.5f}", name + "_right_ms": f"{b:.5f}",
                                    name + "_delta_ms": f"{b-a:.5f}"})
                        deltas[name].append(b-a)
                    pairs.append(row)
                for metric, delta in deltas.items():
                    col = 0 if metric == "wall" else 1
                    typical = [median(blocks[view, i, s][col] for i in range(1, 7)) for s in (left, right)]
                    summaries.append(dict(run=folder.name, view=view, metric=metric, left=left, right=right,
                                          left_ms=f"{typical[0]:.5f}", right_ms=f"{typical[1]:.5f}",
                                          median_paired_right_minus_left_ms=f"{median(delta):.5f}",
                                          min_paired_ms=f"{min(delta):.5f}", max_paired_ms=f"{max(delta):.5f}",
                                          right_faster_pairs=sum(x < 0 for x in delta), pairs=len(delta)))
                    print(f"{folder.name} {view} {metric} {right} - {left}: {median(delta):+.3f} ms"
                          f" [{min(delta):+.3f}, {max(delta):+.3f}]; {right} faster in {sum(x < 0 for x in delta)}/6")
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "canopy-pairs.csv", pairs)
    write_csv(output / "canopy-timing.csv", summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path, help="Player output directories containing canopy-frames.csv")
    parser.add_argument("--out", type=Path, help="CSV destination; defaults to the first Player's directory")
    args = parser.parse_args()
    summarize(args.folders, args.out or args.folders[0])

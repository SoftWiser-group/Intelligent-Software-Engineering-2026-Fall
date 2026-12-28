"""Recalculate the slide 7–9 metrics from ProductGrapher's archived results."""

import argparse
import json
from pathlib import Path


def weighted_score(nodes, grades, prefix=""):
    """Recompute every group from the individual judgments, ignoring saved totals."""
    total = 0
    for i, node in enumerate(nodes):
        key = f"{prefix}.{i}" if prefix else str(i)
        children = node.get("sub_tasks")
        score = weighted_score(children, grades, key) if children else grades[key]
        total += node["weight"] * score
    return total / sum(node["weight"] for node in nodes)


def main(project):
    cache = json.loads((project / "docs/答辩/历史版本/How2Trust-答辩缓存实测.json").read_bytes())
    graph = cache["GraphRAG"]
    replay = graph["testOnlyDeepSeekReplay"]
    print(f"GraphRAG 只加测试：复用 {replay['cached']}/{replay['total']} 批，"
          f"新增 {replay['modelCalls']} 次请求，生成 {replay['items']} 项讲解。")
    reduction = 1 - graph["draftCharsMiss"] / graph["draftCharsFull"]
    print(f"GraphRAG 改排序：初读命中 {graph['actualDraftCacheEditedHits']}/{graph['batches']} 批，"
          f"初读正文字符减少 {reduction:.2%}。")

    dotenv = cache["python-dotenv"]
    cold, warm = dotenv["coldFixture"], dotenv["warmFixture"]
    reduction = 1 - warm["inputChars"] / cold["inputChars"]
    print(f"python-dotenv 条件改写：全流程请求从 {sum(cold['calls'].values())} 次降到 "
          f"{sum(warm['calls'].values())} 次，输入字符减少 {reduction:.2%}。")

    report = json.loads((project / "examples/graphrag-a398cc38/scores.json").read_bytes())
    grades = {row["path"]: row["score"] for row in report["criteria"]}
    score = weighted_score(report["scoredRubrics"], grades)
    print(f"CodeWikiBench：覆盖 {sum(grades.values())}/{len(grades)} 项，"
          f"分层加权得分 {score * 100:.2f}/100。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="本地 ProductGrapher 源码根目录")
    main(parser.parse_args().project)

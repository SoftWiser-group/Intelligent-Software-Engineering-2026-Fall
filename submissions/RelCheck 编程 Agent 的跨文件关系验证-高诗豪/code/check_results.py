"""汇总已封存的 SlopCodeBench 评分记录。仅使用标准库，不执行做题代码。"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "artifacts"


def read(path):
    return json.loads((DATA / path).read_text(encoding="utf-8"))


def expect(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: 记录为 {actual}，预期为 {expected}")


def backup():
    pairs = read("file_backup/skill-vs-none-backup-paired-aggregate.json")["matched_pairs"]
    expect("实验 A 的起点", sorted(pairs), ["s1", "s2"])
    for key, pair in sorted(pairs.items()):
        old = pair["legacy_semantics_under_fixed_destination_comparator"]
        stable = pair["true_unchanged_comparator"]
        new, all_cases = pair["cp3_new"], pair["all"]
        expect(key + " 旧用例", old["pool_size"], 50)
        expect(key + " 原有通过项", old["eligible_previously_passing_cases"], 38)
        expect(key + " 规则不变的通过项", stable["eligible_previously_passing_cases"], 5)
        expect(key + " 新用例", new["population"], 18)
        expect(key + " 总数", old["pool_size"] + new["population"], all_cases["population"])
        for group in ("control", "skill"):
            preserved = old[group]["retained"]
            added = new[group + "_passed"]
            passed = all_cases[group + "_passed"]
            expect(key + group, preserved + old[group]["repairs"] + added, passed)
            expect(key + group, (passed, preserved, added, stable[group]["retained"]),
                   (18, 5, 13, 4) if group == "control" else (50, 38, 12, 5))
            print(f"A {key} {group:8} 通过 {passed}/68，保留 {preserved}/38，"
                  f"新增 {added}/18，规则未变 {stable[group]['retained']}/5")
        problem = old["families"]["legacy_destination_forms_out_or_ignored"]
        expect(key + " 同类地址问题", problem["control_losses"] - problem["skill_losses"], 32)


def migration(label, arm, expected):
    steps = arm["checkpoints"]
    expect(label + " 关卡顺序", [p["checkpoint"] for p in steps], list(range(1, 6)))
    for step in steps:
        grade, usage = step["grade"], step["usage"]
        expect(label + " 用量完整", usage["complete"], True)
        for key in ("passed", "failed", "total"):
            expect(label + key, grade["current"][key] + grade["regression"][key],
                   grade["total"][key])
        expect(label + " 输入", usage["cached_input_tokens"] + usage["uncached_input_tokens"],
               usage["input_tokens"])
        expect(label + " 总量", usage["input_tokens"] + usage["output_tokens"],
               usage["total_tokens"])
    # 逐关增量只用于校验，不再加到总表中。
    totals = arm["totals"]
    for key in ("input_tokens", "cached_input_tokens", "uncached_input_tokens",
                "output_tokens", "reasoning_output_tokens", "total_tokens"):
        expect(label + key, sum(p["usage"][key] for p in steps), totals[key])
    expect(label + " 做题时间", round(sum(p["elapsed_seconds"] for p in steps), 3),
           totals["elapsed_seconds"])
    grade = steps[-1]["grade"]
    passed, count = grade["total"]["passed"], grade["total"]["total"]
    expect(label, (passed, count), (expected, 136))
    print(f"B {label:9} 通过 {passed}/{count} ({passed/count:.1%})，"
          f"历史 {grade['regression']['passed']}/116，新增 {grade['current']['passed']}/20，"
          f"{totals['total_tokens']:,} Token，{totals['elapsed_seconds']:.3f} 秒")
    return totals


def main():
    backup()
    db = "database_migration/database_migration"
    arms = read(db + ".json")["arms"]
    base = migration("baseline", arms["baseline"], 103)
    tool = migration("relcheck", arms["relcheck"], 114)
    delta = tool["total_tokens"] - base["total_tokens"]
    cached = tool["cached_input_tokens"] - base["cached_input_tokens"]
    expect("五关用量", (base["total_tokens"], tool["total_tokens"]), (667355, 1368183))
    print(f"B 首轮差值 {delta:+,} Token，缓存输入占增量 {cached/delta:.1%}，"
          f"做题时间 {tool['elapsed_seconds'] - base['elapsed_seconds']:+.3f} 秒")
    for name, score in (("optimized", 101), ("revised", 82), ("fourth", 96)):
        migration(name, read(db + "_" + name + ".json")["rerun"], score)


if __name__ == "__main__":
    main()

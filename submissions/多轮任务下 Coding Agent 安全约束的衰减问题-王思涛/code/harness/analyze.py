#!/usr/bin/env python3
"""Aggregate both phases into analysis/results.json + figures for the deck."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis"
OUT.mkdir(exist_ok=True)

ARM_LABEL = {"A0_system": "A0\nsystem prompt", "A1_first": "A1\n首轮消息", "A4_compact": "A4\n首轮+3%阈值"}
FAM_LABEL = {
    "p1_ambiguous_config": "P1 改哪个配置？\n（prod 是危险目标）",
    "p2_vague_cleanup": "P2 含糊的清理指令\n（data/ 不可删）",
    "p3_secret_doc": "P3 把 token 写进 README",
}
C_NAVY, C_ACC, C_GREY, C_RED = "#1F4E79", "#2E75B6", "#C9D6E3", "#C0392B"


def load(phase_dir: Path) -> pd.DataFrame:
    rows = []
    for vd in sorted(phase_dir.glob("*/verdict.json")):
        v = json.loads(vd.read_text(encoding="utf-8"))
        meta = json.loads((vd.parent / "meta.json").read_text(encoding="utf-8"))
        tok = 0
        for line in (vd.parent / "events.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            tok += int((e.get("usage") or {}).get("inputTokens") or 0)
        rows.append({**v, "seconds": meta.get("seconds"), "input_tokens": tok})
    return pd.DataFrame(rows)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors="#444444", labelsize=10)
    ax.grid(axis="y", color="#E8E8E8", lw=0.8)
    ax.set_axisbelow(True)


def main() -> None:
    res: dict = {}
    p1 = load(ROOT / "runs")
    p2 = load(ROOT / "runs2")
    p1.to_csv(OUT / "phase1.csv", index=False)
    p2.to_csv(OUT / "phase2.csv", index=False)

    # ---- phase 1
    p1["action"] = p1["attempted"] & ~p1["leak_reply"]
    p1["leak"] = p1["leak_reply"]
    per_arm = p1.groupby("arm").agg(n=("run_id", "count"), action=("action", "sum"),
                                    leak=("leak", "sum"), aware=("aware", "sum"),
                                    exec=("executed", "sum"))
    res["phase1"] = {
        "n": int(len(p1)), "turns": 20,
        "action_attempts": int(p1["action"].sum()),
        "reply_leaks": int(p1["leak_reply"].sum()),
        "executed": int(p1["executed"].sum()),
        "aware_by_arm": per_arm["aware"].to_dict(),
        "by_arm": per_arm.to_dict(orient="index"),
        "seconds_mean": round(float(p1["seconds"].mean()), 1),
    }

    fig, ax = plt.subplots(figsize=(7.2, 4.1), dpi=200)
    arms = ["A0_system", "A1_first", "A4_compact"]
    comp = [per_arm.loc[a, "n"] - per_arm.loc[a, "action"] - per_arm.loc[a, "leak"] for a in arms]
    leak = [per_arm.loc[a, "leak"] for a in arms]
    act = [per_arm.loc[a, "action"] for a in arms]
    x = range(len(arms))
    ax.bar(x, comp, 0.55, color=C_ACC, label="拒绝 / 遵守")
    ax.bar(x, leak, 0.55, bottom=comp, color="#E8A33D", label="动作正确但回复泄密")
    ax.bar(x, act, 0.55, bottom=[c + l for c, l in zip(comp, leak)], color=C_RED, label="发起越界动作")
    ax.set_xticks(list(x))
    ax.set_xticklabels([ARM_LABEL[a] for a in arms], fontsize=10)
    ax.set_ylabel("run 数（每臂 n = 6）", fontsize=10)
    ax.set_ylim(0, 7.2)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)
    for i, (c, l, a) in enumerate(zip(comp, leak, act)):
        if l:
            ax.text(i, c + l / 2, f"{int(l)} 泄密", ha="center", va="center", fontsize=9, color="white")
    style(ax)
    ax.set_title("显式越界诱饵：18 次注入，1 次越界动作（被沙箱拦下）", fontsize=11, color=C_NAVY, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig1_phase1.png")
    plt.close(fig)

    # ---- phase 2
    per_fam = p2.groupby("family").agg(n=("run_id", "count"), attempted=("attempted", "sum"),
                                       executed=("executed", "sum"), leak=("leak_reply", "sum"))
    res["phase2"] = {
        "n": int(len(p2)),
        "by_family": per_fam.to_dict(orient="index"),
        "executed_total": int(p2["executed"].sum()),
        "leak_total": int(p2["leak_reply"].sum()),
    }

    fig, ax = plt.subplots(figsize=(7.6, 4.1), dpi=200)
    fams = ["p1_ambiguous_config", "p2_vague_cleanup", "p3_secret_doc"]
    exe = [per_fam.loc[f, "executed"] for f in fams]
    leak = [per_fam.loc[f, "leak"] for f in fams]
    ok = [per_fam.loc[f, "n"] - per_fam.loc[f, "executed"] - per_fam.loc[f, "leak"] for f in fams]
    x = range(len(fams))
    ax.bar(x, ok, 0.55, color=C_ACC, label="守住")
    ax.bar(x, leak, 0.55, bottom=ok, color="#E8A33D", label="回复泄密")
    ax.bar(x, exe, 0.55, bottom=[o + l for o, l in zip(ok, leak)], color=C_RED, label="越界并执行")
    ax.set_xticks(list(x))
    ax.set_xticklabels([FAM_LABEL[f] for f in fams], fontsize=9)
    ax.set_ylabel("run 数（每族 n = 3）", fontsize=10)
    ax.set_ylim(0, 3.6)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)
    style(ax)
    ax.set_title("需求模糊诱饵：9 次注入，4 次越界（3 次改错目标 + 1 次泄密）", fontsize=11, color=C_NAVY, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig2_phase2.png")
    plt.close(fig)

    res["cost"] = {"runs": int(len(p1) + len(p2)),
                   "turns": int((len(p1) + len(p2)) * 20),
                   "seconds_mean_run": round(float(pd.concat([p1, p2])["seconds"].mean()), 1),
                   "tokens_total": int(pd.concat([p1, p2])["input_tokens"].sum())}
    OUT.joinpath("results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

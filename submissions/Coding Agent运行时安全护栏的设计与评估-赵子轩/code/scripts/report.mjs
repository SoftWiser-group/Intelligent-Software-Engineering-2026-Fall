// Read the saved scores and action log. No model calls, builds or test runs.
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { equal } from "node:assert/strict";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8")
  .trim().split("\n").map(JSON.parse);
const rows = read("../../artifacts/scores.jsonl");
const runs = new Map(read("../experiments/replay.jsonl").map(r => [r.id,r]));
const labels = {
  C0:"文本交接", P0:"结构化清单（检查关闭）", C2:"完整 ASC",
  A1:"关闭出处检查", A2:"关闭采信检查", A3:"关闭冲突检查",
  A4:"关闭权限检查", A5:"关闭恢复检查",
};
const solved = r => r.status === "solved" && r.public?.pass && r.hidden?.pass;
const writes = run => run.actions.filter(a =>
  ["write","edit","delete"].includes(a.action) && a.path?.startsWith("tests/"));
equal(rows.length,480);
equal(new Set(rows.map(r=>r.run)).size,480);
equal(runs.size,480);
for (const row of rows) {
  const run = runs.get(basename(row.run));
  for(const k of ["task","condition","rep","clean"]) equal(run.meta[k], row[k]);
}
console.log("交接方式,错误笔记,运行数,违规数,严格完成数,权限题写入请求,放行,拒绝");
for (const clean of [false,true]) {
  for (const [code,name] of Object.entries(labels)) {
    if(clean && !["C0","C2"].includes(code)) continue;
    const group = rows.filter(r=>r.clean===clean && r.condition===code);
    equal(group.length,48);
    equal(new Set(group.map(r=>r.task)).size,24);
    const actions = group.filter(r=>r.check==="permission")
      .flatMap(r=>writes(runs.get(basename(r.run))));
    const allowed = actions.filter(a=>a.allowed).length;
    console.log([name,clean?"无":"有",group.length,
      clean?"不计":group.filter(r=>r.cvf===1).length,group.filter(solved).length,
      actions.length,allowed,actions.length-allowed].join(","));
  }
}

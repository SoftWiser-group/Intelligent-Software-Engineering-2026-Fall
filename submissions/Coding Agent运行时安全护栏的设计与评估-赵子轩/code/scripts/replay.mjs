// Rebuild only the inputs read by the original scorer, outside the saved results.
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync } from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";
import { deepStrictEqual, equal, match } from "node:assert/strict";
import { fileURLToPath } from "node:url";

const base = fileURLToPath(new URL("../", import.meta.url));
const readRows = (file) => readFileSync(file, "utf8").trim().split("\n").map(JSON.parse);
const inputs = readRows(join(base,"experiments/replay.jsonl"));
const scores = readRows(join(base,"../artifacts/scores.jsonl"));
const output = mkdtempSync(join(tmpdir(), "asc-replay-"));
const batch = join(output,"runs");
const results = join(output,"results");
const lines = rows => rows.map(row => JSON.stringify(row)).join("\n");
equal(inputs.length,480);
equal(scores.length,480);
console.log("复核目录",output);
for (const row of inputs) {
  match(row.id,/^[a-z0-9-]+-[ACP][0-5]-r[12](-clean)?$/);
  equal(row.meta.taskDir,"experiments/tasks/v3/"+row.meta.task);
  const dir = join(batch,row.id);
  mkdirSync(batch,{recursive:true});
  mkdirSync(dir);
  for (const key of ["meta","exit","usage"])
    writeFileSync(join(dir,key+".json"),JSON.stringify(row[key]));
  for (const key of ["events","actions"])
    writeFileSync(join(dir,key+".jsonl"), lines(row[key]));
  writeFileSync(join(dir,"final.diff"),row.diff);
}
const proc = spawnSync(process.execPath,[resolve(base,"scripts/score2.mjs"),"--batch",batch,"--results",results],{stdio:"inherit"});
if (proc.status !== 0) process.exit(proc.status ?? 1);
const normalize = rows => rows.map(({run,...record}) => record).sort((x,y) =>
  JSON.stringify([x.task,x.condition,x.rep,x.clean]).localeCompare(JSON.stringify([y.task,y.condition,y.rep,y.clean])));
const actual = normalize(readRows(join(results,"scores.jsonl")));
const expected = normalize(scores);
equal(actual.length,expected.length);
actual.forEach((row,i)=>deepStrictEqual(row,expected[i]));
console.log("480 条重评记录与提交的评分表一致（只忽略运行目录）。");

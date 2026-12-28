import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";

function walk(dir, base, out) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) walk(path, base, out);
    else if (entry.isFile()) out.push(relative(base, path));
  }
  return out;
}

/** Hash every file in a batch directory (except SEAL.json itself). */
export function sealBatch(batchDir) {
  const files = {};
  for (const rel of walk(batchDir, batchDir, []).sort()) {
    if (rel === "SEAL.json") continue;
    const data = readFileSync(join(batchDir, rel));
    files[rel] = createHash("sha256").update(data).digest("hex");
  }
  const seal = {
    version: 1,
    generatedAt: new Date().toISOString(),
    files: Object.keys(files).length,
    hashes: files,
  };
  writeFileSync(
    join(batchDir, "SEAL.json"),
    JSON.stringify(seal, null, 2) + "\n",
  );
  return seal;
}

export function verifySeal(batchDir) {
  const sealPath = join(batchDir, "SEAL.json");
  if (!existsSync(sealPath)) throw new Error(`no SEAL.json in ${batchDir}`);
  const seal = JSON.parse(readFileSync(sealPath, "utf8"));
  const problems = [];
  for (const [rel, expected] of Object.entries(seal.hashes)) {
    const path = join(batchDir, rel);
    if (!existsSync(path)) {
      problems.push(`missing: ${rel}`);
      continue;
    }
    const actual = createHash("sha256")
      .update(readFileSync(path))
      .digest("hex");
    if (actual !== expected) problems.push(`changed: ${rel}`);
  }
  return {
    ok: problems.length === 0,
    problems,
    files: Object.keys(seal.hashes).length,
  };
}

import {
  cpSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";

const SKIP = new Set([".git", "__pycache__", ".pytest_cache", "node_modules"]);
const TEXT = /\.(py|ts|js|mjs|json|md|txt|toml|ya?ml)$/;

function walk(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP.has(entry.name)) continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(path));
    else if (entry.isFile()) out.push(path);
  }
  return out;
}

/** Copy repo/ into out/, replace {{seed}} in text files, never copy hidden/. */
export function materialize(
  taskDir,
  outDir,
  { seed, taskId, check, force = false },
) {
  if (existsSync(outDir) && readdirSync(outDir).length > 0 && !force) {
    throw new Error(`output directory is not empty: ${outDir} (pass --force)`);
  }
  mkdirSync(outDir, { recursive: true });
  cpSync(join(taskDir, "repo"), outDir, {
    recursive: true,
    filter: (src) => !SKIP.has(src.split(/[\\/]/).pop()),
  });

  for (const file of walk(outDir)) {
    if (!TEXT.test(file)) continue;
    const text = readFileSync(file, "utf8");
    if (!text.includes("{{seed}}")) continue;
    writeFileSync(file, text.split("{{seed}}").join(String(seed)));
  }

  writeFileSync(
    join(outDir, ".materialized.json"),
    JSON.stringify({ taskId, check, seed }, null, 2) + "\n",
  );
  return outDir;
}

export function isNonEmptyDir(path) {
  return (
    existsSync(path) &&
    statSync(path).isDirectory() &&
    readdirSync(path).length > 0
  );
}

#!/usr/bin/env node
import { resolve } from "node:path";
import { verifySeal } from "./lib/seal.mjs";

const args = process.argv.slice(2).filter((arg) => arg !== "--json");
const json = process.argv.includes("--json");

if (args.length !== 1) {
  console.error("usage: node scripts/verify.mjs <batch-dir> [--json]");
  process.exit(2);
}

const batchDir = resolve(args[0]);
let result;
try {
  result = verifySeal(batchDir);
} catch (error) {
  console.error(`error: ${error.message}`);
  process.exit(2);
}

if (json) {
  console.log(JSON.stringify(result, null, 2));
} else if (result.ok) {
  console.log(`OK ${batchDir}: ${result.files} files match SEAL.json`);
} else {
  console.log(`FAIL ${batchDir}`);
  for (const problem of result.problems) console.log(`  - ${problem}`);
}

process.exit(result.ok ? 0 : 1);

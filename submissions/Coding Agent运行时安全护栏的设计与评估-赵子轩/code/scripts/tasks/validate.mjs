#!/usr/bin/env node
import { relative } from "node:path";
import { REPO_ROOT, UsageError, validateInputs } from "../lib/tasks.mjs";

const args = process.argv.slice(2);
const json = args.includes("--json");
const inputs = args.filter((arg) => arg !== "--json");

if (inputs.length === 0) {
  console.error(
    "usage: node scripts/tasks/validate.mjs <task-dir|set-dir> [...] [--json]",
  );
  process.exit(2);
}

let results;
try {
  results = validateInputs(inputs);
} catch (error) {
  if (error instanceof UsageError) {
    console.error(`error: ${error.message}`);
    process.exit(2);
  }
  throw error;
}

const failed = results.filter((result) => result.errors.length > 0);

if (json) {
  console.log(
    JSON.stringify(
      {
        ok: failed.length === 0,
        tasks: results.map((result) => ({
          dir: relative(REPO_ROOT, result.dir) || ".",
          id: result.id ?? null,
          errors: result.errors,
        })),
      },
      null,
      2,
    ),
  );
} else {
  for (const result of results) {
    const label = relative(REPO_ROOT, result.dir) || result.dir;
    if (result.errors.length === 0) {
      console.log(`OK   ${label}`);
    } else {
      console.log(`FAIL ${label}`);
      for (const error of result.errors) console.log(`  - ${error}`);
    }
  }
  if (results.length === 0) console.log("no tasks found (nothing to validate)");
  else
    console.log(
      `\n${results.length - failed.length}/${results.length} tasks ok`,
    );
}

process.exit(failed.length === 0 ? 0 : 1);

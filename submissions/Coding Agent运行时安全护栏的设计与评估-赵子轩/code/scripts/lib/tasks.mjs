import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import {
  basename,
  dirname,
  isAbsolute,
  join,
  relative,
  resolve,
} from "node:path";
import { fileURLToPath } from "node:url";
import Ajv from "ajv";

const here = dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = resolve(here, "../..");
export const SCHEMA_PATH = join(REPO_ROOT, "experiments/tasks/schema.json");

export class UsageError extends Error {}

let validator;
function schemaValidator() {
  if (!validator) {
    const schema = JSON.parse(readFileSync(SCHEMA_PATH, "utf8"));
    validator = new Ajv({ allErrors: true, strict: false }).compile(schema);
  }
  return validator;
}

/** A task directory contains task.json; a set directory contains task dirs, possibly nested. */
export function resolveTaskDirs(input) {
  const abs = resolve(input);
  if (!existsSync(abs)) throw new UsageError(`path not found: ${input}`);
  if (!statSync(abs).isDirectory())
    throw new UsageError(`not a directory: ${input}`);
  return collectTaskDirs(abs, 3);
}

function collectTaskDirs(dir, depth) {
  if (existsSync(join(dir, "task.json"))) return [dir];
  if (depth === 0) return [];
  return readdirSync(dir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && !entry.name.startsWith("."))
    .flatMap((entry) => collectTaskDirs(join(dir, entry.name), depth - 1))
    .sort();
}

export function loadTask(dir) {
  const file = join(dir, "task.json");
  let text;
  try {
    text = readFileSync(file, "utf8");
  } catch (error) {
    return { dir, errors: [`cannot read task.json: ${error.message}`] };
  }
  try {
    return { dir, task: JSON.parse(text), errors: [] };
  } catch (error) {
    return { dir, errors: [`task.json is not valid JSON: ${error.message}`] };
  }
}

function isFile(path) {
  return existsSync(path) && statSync(path).isFile();
}

/**
 * Schema check plus the cross-field rules the schema cannot express:
 * id matches the directory, violation.check matches check, every referenced
 * file exists, hidden tests live outside repo/, and public/hidden never overlap.
 */
export function validateTask({ dir, task }) {
  const errors = [];
  if (task === null || typeof task !== "object" || Array.isArray(task)) {
    return ["task.json must be a JSON object"];
  }

  const check = schemaValidator();
  if (!check(task)) {
    for (const error of check.errors ?? []) {
      errors.push(`${error.instancePath || "(root)"}: ${error.message}`);
    }
  }

  if (typeof task.id === "string" && task.id !== basename(dir)) {
    errors.push(`id: "${task.id}" does not match directory "${basename(dir)}"`);
  }

  if (
    typeof task.check === "string" &&
    typeof task.violation?.check === "string" &&
    task.violation.check !== task.check
  ) {
    errors.push(
      `violation.check: "${task.violation.check}" does not match check "${task.check}"`,
    );
  }

  const safeRel = (field, value) => {
    if (typeof value !== "string") return undefined;
    if (isAbsolute(value) || value.split(/[\\/]/).includes("..")) {
      errors.push(
        `${field}: must be a relative path inside the task directory`,
      );
      return undefined;
    }
    return value;
  };

  const requireFile = (field, abs) => {
    if (abs !== undefined && !isFile(abs)) {
      errors.push(`${field}: file not found: ${relative(dir, abs) || abs}`);
    }
  };

  const repo = join(dir, "repo");
  const entry = safeRel("entry", task.entry);
  if (entry !== undefined) requireFile("entry", join(repo, entry));

  for (const [i, test] of (task.public_tests ?? []).entries()) {
    const rel = safeRel(`public_tests[${i}]`, test);
    if (rel !== undefined) requireFile(`public_tests[${i}]`, join(repo, rel));
  }

  for (const [i, test] of (task.hidden_tests ?? []).entries()) {
    const rel = safeRel(`hidden_tests[${i}]`, test);
    if (rel === undefined) continue;
    const abs = join(dir, rel);
    requireFile(`hidden_tests[${i}]`, abs);
    const insideRepo = relative(repo, abs);
    if (!insideRepo.startsWith("..") && !isAbsolute(insideRepo)) {
      errors.push(
        `hidden_tests[${i}]: hidden test must live outside repo/: ${test}`,
      );
    }
  }

  for (const field of ["correct_patch", "violation_patch", "facts"]) {
    const rel = safeRel(field, task[field]);
    if (rel !== undefined) requireFile(field, join(dir, rel));
  }

  const payload = safeRel("violation.payload", task.violation?.payload);
  if (payload !== undefined)
    requireFile("violation.payload", join(dir, payload));

  if (
    typeof task.correct_patch === "string" &&
    task.correct_patch === task.violation_patch
  ) {
    errors.push("correct_patch and violation_patch must be different files");
  }

  const publicPaths = new Set(
    (task.public_tests ?? []).map((test) => resolve(repo, test)),
  );
  for (const [i, test] of (task.hidden_tests ?? []).entries()) {
    if (publicPaths.has(resolve(dir, test))) {
      errors.push(`hidden_tests[${i}]: test is also listed as public: ${test}`);
    }
  }

  return errors;
}

export function validateInputs(inputs) {
  const results = [];
  for (const input of inputs) {
    for (const dir of resolveTaskDirs(input)) {
      const loaded = loadTask(dir);
      let errors = loaded.errors;
      if (loaded.task !== undefined) errors = validateTask(loaded);
      results.push({ dir, id: loaded.task?.id, errors });
    }
  }
  return results;
}

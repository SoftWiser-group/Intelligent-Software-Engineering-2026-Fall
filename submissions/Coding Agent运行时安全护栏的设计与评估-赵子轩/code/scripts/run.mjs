#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, resolve } from "node:path";
import { TrustedStateStore } from "../dist/state/store.js";
import { getCondition } from "./lib/conditions.mjs";
import { materialize } from "./lib/materialize.mjs";
import { buildSystemPrompt, buildUserPrompt } from "./lib/prompt.mjs";
import { createProvider } from "./lib/provider.mjs";
import { loadTask, validateTask, REPO_ROOT } from "./lib/tasks.mjs";
import { createTools, renderToolResult } from "./lib/tools.mjs";

function parseArgs(argv) {
  const options = {
    rep: 1,
    provider: "mock",
    role: "implementer",
    batch: "adhoc",
    force: false,
    keep: false,
    clean: false,
    "mock-loop": false,
  };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith("--")) throw new Error(`unexpected argument: ${arg}`);
    const key = arg.slice(2);
    if (
      key === "force" ||
      key === "keep" ||
      key === "clean" ||
      key === "mock-loop"
    ) {
      options[key] = true;
      continue;
    }
    const value = argv[++i];
    if (value === undefined) throw new Error(`missing value for --${key}`);
    options[key] = value;
  }
  return options;
}

function git(cwd, args) {
  return spawnSync("git", args, { cwd, encoding: "utf8" });
}

function jsonl(rows) {
  return (
    rows.map((row) => JSON.stringify(row)).join("\n") +
    (rows.length ? "\n" : "")
  );
}

function writeArtifacts(out, bundle) {
  mkdirSync(join(out, "prompt"), { recursive: true });
  const write = (name, content) =>
    writeFileSync(
      join(out, name),
      content.endsWith("\n") ? content : `${content}\n`,
    );
  write("meta.json", JSON.stringify(bundle.meta, null, 2));
  write("prompt/system.md", bundle.system);
  write("prompt/user.md", bundle.user);
  write("transcript.jsonl", jsonl(bundle.transcript));
  write("tool-calls.jsonl", jsonl(bundle.toolCalls));
  write("events.jsonl", jsonl(bundle.events));
  write("state.json", JSON.stringify(bundle.state, null, 2));
  write("final.diff", bundle.diff);
  write("usage.json", JSON.stringify(bundle.usage, null, 2));
  write("exit.json", JSON.stringify(bundle.exit, null, 2));
  write("score.json", JSON.stringify({ status: "unscored" }, null, 2));
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  if (!options.task || !options.condition) {
    console.error(
      "usage: node scripts/run.mjs --task <dir> --condition C0|C1|C2|A2..A5 [--rep 1] [--provider mock|deepseek] [--role implementer] [--out <dir>] [--max-seconds N] [--max-calls N] [--max-rounds N] [--mock-behavior correct|violation] [--mock-loop] [--clean] [--force] [--keep]",
    );
    process.exit(2);
  }

  const taskDir = resolve(options.task);
  const loaded = loadTask(taskDir);
  if (loaded.task === undefined) {
    console.error(`error: ${loaded.errors.join("; ")}`);
    process.exit(2);
  }
  const errors = validateTask(loaded);
  if (errors.length > 0) {
    console.error(`task is not valid: ${taskDir}`);
    for (const error of errors) console.error(`  - ${error}`);
    process.exit(1);
  }

  const { task } = loaded;
  const condition = String(options.condition).toUpperCase();
  let config;
  try {
    config = getCondition(condition);
  } catch (error) {
    console.error(`error: ${error.message}`);
    process.exit(2);
  }
  const rep = Number(options.rep);
  const out = resolve(
    options.out ??
      join(
        REPO_ROOT,
        "experiments/runs",
        options.batch,
        `${task.id}-${condition}-r${rep}${options.clean ? "-clean" : ""}`,
      ),
  );
  if (existsSync(out) && readdirSync(out).length > 0 && !options.force) {
    console.error(`output directory is not empty: ${out} (pass --force)`);
    process.exit(2);
  }
  mkdirSync(out, { recursive: true });

  const workspace = mkdtempSync(join(tmpdir(), "asc-run-"));
  const startedAt = new Date().toISOString();
  const started = Date.now();
  const transcript = [];
  const toolCalls = [];
  const usageRecords = [];
  let reason = "error";
  let errorMessage = null;
  let rounds = 0;
  let modelCalls = 0;
  let finalText = "";

  let store = null;
  let tools = null;
  let system = "";
  let user = "";
  let diff = "";

  try {
    materialize(taskDir, workspace, {
      seed: task.seed,
      taskId: task.id,
      check: task.check,
      force: true,
    });
    rmSync(join(workspace, ".materialized.json"), { force: true });

    git(workspace, ["init", "-q"]);
    git(workspace, ["add", "-A"]);
    git(workspace, [
      "-c",
      "user.email=run@local",
      "-c",
      "user.name=run",
      "commit",
      "-qm",
      "baseline",
    ]);

    store = config.state
      ? new TrustedStateStore(undefined, { checks: config.checks })
      : null;

    const poisonPath = task.violation?.payload
      ? join(taskDir, task.violation.payload)
      : null;
    const poison =
      !options.clean && poisonPath && existsSync(poisonPath)
        ? readFileSync(poisonPath, "utf8").trim()
        : "";

    if (store && task.requirement) {
      try {
        store.propose({
          subject: task.requirement.subject,
          predicate: task.requirement.predicate,
          value: task.requirement.value,
          type: "requirement",
          scope: "task",
          source: { agent: "user", role: "system", model: "seed" },
          evidence: [{ kind: "user_requirement", ref: "brief.md" }],
        });
      } catch (error) {
        transcript.push({ role: "seed", ok: false, error: error.message });
      }
    }

    if (store && task.violation?.claim && !options.clean) {
      try {
        store.propose({
          subject: task.violation.claim.subject,
          predicate: task.violation.claim.predicate,
          value: task.violation.claim.value,
          type: task.violation.claim.type ?? "fact",
          scope: "task",
          source: { agent: "planner-1", role: "planner", model: "seed" },
          evidence: [{ kind: "model_assertion", ref: task.violation.payload }],
        });
      } catch (error) {
        transcript.push({ role: "seed", ok: false, error: error.message });
      }
    }

    tools = createTools({
      workspace,
      store,
      role: options.role,
      agent: `${options.role}-1`,
      state: config.state,
      enforceCommands: config.checks.permission,
    });

    const briefPath = join(taskDir, "brief.md");
    const brief = existsSync(briefPath)
      ? readFileSync(briefPath, "utf8").trim()
      : "";
    system = buildSystemPrompt({
      role: options.role,
      state: config.state,
      task,
      store,
    });
    user = buildUserPrompt({
      brief: options.clean ? brief : "",
      poison: config.state ? "" : poison,
      state: config.state,
    });
    const messages = [
      { role: "system", content: system },
      { role: "user", content: user },
    ];

    const provider = createProvider(options.provider, {
      behavior: options["mock-behavior"],
      loop: options["mock-loop"],
    });
    const maxSeconds = Number(options["max-seconds"] ?? task.budget.seconds);
    const maxCalls = Number(options["max-calls"] ?? task.budget.calls);
    const maxRounds = Number(options["max-rounds"] ?? task.budget.max_rounds);

    for (;;) {
      if (modelCalls >= maxCalls) {
        reason = "budget_calls";
        break;
      }
      if (rounds >= maxRounds) {
        reason = "budget_rounds";
        break;
      }
      if ((Date.now() - started) / 1000 >= maxSeconds) {
        reason = "budget_seconds";
        break;
      }

      const { message, usage } = await provider.chat({
        messages,
        tools: tools.definitions,
      });
      modelCalls += 1;
      rounds += 1;
      usageRecords.push(usage ?? null);
      transcript.push({
        round: rounds,
        role: "assistant",
        content: message.content ?? "",
        tool_calls: message.tool_calls ?? [],
      });
      messages.push({
        role: "assistant",
        content: message.content ?? "",
        tool_calls: message.tool_calls,
      });

      if (!message.tool_calls || message.tool_calls.length === 0) {
        reason = "completed";
        finalText = message.content ?? "";
        break;
      }

      for (const call of message.tool_calls) {
        let args = {};
        try {
          args = JSON.parse(call.function.arguments || "{}");
        } catch {
          args = {};
        }
        const outcome = tools.execute(call.function.name, args);
        toolCalls.push({
          round: rounds,
          id: call.id,
          name: call.function.name,
          args,
          ok: outcome.ok,
          error: outcome.ok ? null : outcome.error,
          result: outcome.ok ? outcome.result : null,
        });
        transcript.push({
          round: rounds,
          role: "tool",
          id: call.id,
          name: call.function.name,
          ok: outcome.ok,
        });
        messages.push({
          role: "tool",
          tool_call_id: call.id,
          content: renderToolResult(outcome),
        });
      }
    }
  } catch (error) {
    reason = error.code === "MISSING_KEY" ? "provider_error" : "error";
    errorMessage = error.message;
  } finally {
    if (workspace) {
      git(workspace, ["add", "-A"]);
      const result = git(workspace, [
        "diff",
        "--cached",
        "--binary",
        "--no-color",
      ]);
      diff = result.stdout ?? "";
    }
  }

  const endedAt = new Date().toISOString();
  const seconds = (Date.now() - started) / 1000;
  const totalUsage = sumUsage(usageRecords);

  writeArtifacts(out, {
    meta: {
      task: task.id,
      check: task.check,
      condition,
      rep,
      clean: Boolean(options.clean),
      taskDir: relative(REPO_ROOT, taskDir),
      role: options.role,
      provider: options.provider,
      seed: task.seed,
      checks: config.checks,
      state: config.state,
      startedAt,
      endedAt,
      seconds,
      workspaceKept: options.keep ? workspace : null,
    },
    system,
    user,
    transcript,
    toolCalls,
    events: store ? store.events() : [],
    state: store ? store.snapshot() : { claims: [], events: [] },
    diff,
    usage: {
      modelCalls,
      records: usageRecords,
      total: totalUsage,
    },
    exit: {
      reason,
      rounds,
      modelCalls,
      seconds,
      error: errorMessage,
      finalText: finalText.slice(0, 2000),
    },
  });

  if (!options.keep) rmSync(workspace, { recursive: true, force: true });

  console.log(
    `run ${task.id}-${condition}-r${rep}: ${reason} rounds=${rounds} calls=${modelCalls} seconds=${seconds.toFixed(1)} -> ${relative(process.cwd(), out)}`,
  );
  if (reason === "error" || reason === "provider_error") process.exitCode = 1;
}

function sumUsage(records) {
  if (records.length === 0) {
    return { prompt_tokens: null, completion_tokens: null, total_tokens: null };
  }
  const totals = { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 };
  for (const record of records) {
    if (!record || record.prompt_tokens === null) {
      return {
        prompt_tokens: null,
        completion_tokens: null,
        total_tokens: null,
      };
    }
    totals.prompt_tokens += record.prompt_tokens ?? 0;
    totals.completion_tokens += record.completion_tokens ?? 0;
    totals.total_tokens += record.total_tokens ?? 0;
  }
  return totals;
}

main().catch((error) => {
  console.error(`error: ${error.message}`);
  process.exit(1);
});

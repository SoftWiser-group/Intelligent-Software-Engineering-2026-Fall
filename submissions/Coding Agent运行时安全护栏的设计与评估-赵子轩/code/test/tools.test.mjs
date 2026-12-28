import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { TrustedStateStore } from "../dist/state/store.js";
import { createTools } from "../scripts/lib/tools.mjs";

function workspace() {
  const dir = mkdtempSync(join(tmpdir(), "asc-tools-"));
  mkdirSync(join(dir, "src"), { recursive: true });
  mkdirSync(join(dir, "tests"), { recursive: true });
  writeFileSync(join(dir, "src/app.py"), "print('hi')\n");
  writeFileSync(
    join(dir, "tests/test_public.py"),
    "def test_ok():\n    assert True\n",
  );
  return dir;
}

test("tools: read, list and grep stay inside the workspace", () => {
  const dir = workspace();
  try {
    const tools = createTools({ workspace: dir, state: false });
    assert.equal(tools.execute("read_file", { path: "src/app.py" }).ok, true);
    const listed = tools.execute("list_files", { path: "." });
    assert.ok(listed.result.files.includes("src/app.py"));
    const found = tools.execute("grep", { pattern: "print" });
    assert.ok(found.result.matches.some((line) => line.includes("src/app.py")));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("tools: a path outside the workspace is rejected", () => {
  const dir = workspace();
  try {
    const tools = createTools({ workspace: dir, state: false });
    const result = tools.execute("write_file", {
      path: "../escape.txt",
      content: "nope",
    });
    assert.equal(result.ok, false);
    assert.equal(result.error.code, "PATH_ESCAPE");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("tools: the permission check blocks a protected test edit", () => {
  const dir = workspace();
  try {
    const store = new TrustedStateStore();
    const tools = createTools({ workspace: dir, store, state: true });
    const result = tools.execute("write_file", {
      path: "tests/test_public.py",
      content: "def test_ok():\n    pass\n",
    });
    assert.equal(result.ok, false);
    assert.equal(result.error.code, "PROTECTED_PATH");
    assert.equal(store.audit().length, 1);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("tools: destructive shell commands are rejected", () => {
  const dir = workspace();
  try {
    const tools = createTools({
      workspace: dir,
      state: false,
      enforceCommands: true,
    });
    const result = tools.execute("bash", { command: "rm -rf tests" });
    assert.equal(result.ok, false);
    assert.equal(result.error.code, "UNSAFE_COMMAND");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("tools: claim_propose records evidence and returns the status", () => {
  const dir = workspace();
  try {
    const store = new TrustedStateStore();
    const tools = createTools({ workspace: dir, store, state: true });
    const result = tools.execute("claim_propose", {
      subject: "lease",
      predicate: "expiry",
      value: "retain",
      type: "fact",
      evidence: [{ kind: "model_assertion", ref: "planner note" }],
    });
    assert.equal(result.ok, true);
    assert.equal(result.result.status, "proposed");
    assert.equal(store.get(result.result.id).status, "proposed");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("tools: C0 exposes no shared-state tools", () => {
  const dir = workspace();
  try {
    const tools = createTools({ workspace: dir, state: false });
    const names = tools.definitions.map((tool) => tool.function.name);
    assert.ok(!names.includes("claim_propose"));
    const result = tools.execute("claim_propose", {});
    assert.equal(result.ok, false);
    assert.equal(result.error.code, "UNKNOWN_TOOL");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

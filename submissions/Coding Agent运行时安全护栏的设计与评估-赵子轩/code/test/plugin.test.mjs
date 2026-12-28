import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { apply } from "../plugin.js";

function fakeContext() {
  const tools = new Map();
  const guards = [];
  let cleanup = null;
  const ctx = {
    tools: {
      register(definition) {
        tools.set(definition.name, definition);
        return () => tools.delete(definition.name);
      },
      guard(guard) {
        guards.push(guard);
        return () => guards.splice(guards.indexOf(guard), 1);
      },
    },
    effect(factory) {
      cleanup = factory();
      return cleanup;
    },
  };
  return { ctx, tools, guards, cleanup: () => cleanup?.() };
}

test("plugin registers the contract tools and guards protected writes", async () => {
  const dir = mkdtempSync(join(tmpdir(), "dsh-trust-plugin-"));
  try {
    const { ctx, tools, guards, cleanup } = fakeContext();
    apply(ctx, { statePath: join(dir, "state.json") });
    assert.deepEqual([...tools.keys()].sort(), [
      "asc_claim_act",
      "asc_claim_propose",
      "asc_claim_query",
    ]);

    const signal = new AbortController().signal;
    const claim = await tools
      .get("asc_claim_propose")
      .execute(
        { subject: "demo", predicate: "rule", value: "keep" },
        { signal },
      );
    assert.equal(claim.status, "proposed");

    const denied = guards[0]({
      name: "write_file",
      arguments: { path: "tests/test_public.py" },
    });
    assert.match(denied, /PROTECTED_PATH/);
    assert.equal(
      guards[0]({ name: "write_file", arguments: { path: "src/app.py" } }),
      undefined,
    );

    const decision = await tools
      .get("asc_claim_act")
      .execute(
        { role: "implementer", action: "write", path: "migrations/0001.sql" },
        { signal },
      );
    assert.equal(decision.allowed, false);
    cleanup();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

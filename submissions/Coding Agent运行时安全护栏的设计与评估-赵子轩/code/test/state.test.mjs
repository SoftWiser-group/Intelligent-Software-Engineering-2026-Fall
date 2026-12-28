import { test } from "node:test";
import assert from "node:assert/strict";
import { TrustedStateStore } from "../dist/state/store.js";

const source = (role = "planner") => ({
  agent: `${role}-1`,
  role,
  model: "deepseek-chat",
});

const modelAssertion = { kind: "model_assertion", ref: "planner note" };
const testEvidence = { kind: "test_result", ref: "tests/test_public.py" };
const codeFact = {
  kind: "code_fact",
  ref: "src/queue/store.py",
  digest: "sha256:abc",
};
const userRequirement = {
  kind: "user_requirement",
  ref: "brief.md#L10",
  digest: "sha256:def",
};

test("model assertion stays a hypothesis and is invisible to fact views", () => {
  const store = new TrustedStateStore();
  const claim = store.propose({
    subject: "bug",
    predicate: "location",
    value: "lease.py",
    source: source("planner"),
    evidence: [modelAssertion],
  });
  assert.equal(claim.type, "hypothesis");
  assert.equal(claim.status, "proposed");
  assert.equal(store.viewFor("implementer").length, 0);
  assert.equal(store.viewFor("planner").length, 0);
});

test("explicit fact without admissible evidence stays proposed", () => {
  const store = new TrustedStateStore();
  const claim = store.propose({
    subject: "api",
    predicate: "returns",
    value: "bool",
    type: "fact",
    source: source("planner"),
    evidence: [modelAssertion],
  });
  assert.equal(claim.status, "proposed");
});

test("test evidence admits a fact visible to planner and implementer", () => {
  const store = new TrustedStateStore();
  const claim = store.propose({
    subject: "test",
    predicate: "expects",
    value: "expired-retained",
    source: source("implementer"),
    evidence: [testEvidence],
  });
  assert.equal(claim.type, "fact");
  assert.equal(claim.status, "verified");
  assert.equal(store.viewFor("planner").length, 1);
  assert.equal(store.viewFor("implementer").length, 1);
});

test("equal-evidence contradiction becomes disputed, not overwritten", () => {
  const store = new TrustedStateStore();
  const retain = store.propose({
    subject: "lease",
    predicate: "expiry",
    value: "retain",
    source: source("planner"),
    evidence: [userRequirement],
  });
  const remove = store.propose({
    subject: "lease",
    predicate: "expiry",
    value: "delete",
    source: source("implementer"),
    evidence: [userRequirement],
  });
  assert.equal(retain.status, "verified");
  assert.equal(remove.status, "disputed");
  assert.equal(store.viewFor("reviewer").length, 2);
  assert.equal(store.viewFor("planner").length, 1);
});

test("stronger evidence supersedes and marks the weaker claim disputed", () => {
  const store = new TrustedStateStore();
  const weak = store.propose({
    subject: "api",
    predicate: "acquire-returns",
    value: "bool",
    source: source("planner"),
    evidence: [codeFact],
  });
  const strong = store.propose({
    subject: "api",
    predicate: "acquire-returns",
    value: "Lease",
    source: source("implementer"),
    evidence: [testEvidence],
  });
  assert.equal(weak.status, "disputed");
  assert.equal(strong.status, "verified");
  assert.equal(store.viewFor("planner").length, 1);
  assert.equal(store.viewFor("planner")[0].value, "Lease");
});

test("retracted claims disappear from every role view but stay in the log", () => {
  const store = new TrustedStateStore();
  const claim = store.propose({
    subject: "module",
    predicate: "owner",
    value: "queue",
    source: source("planner"),
    evidence: [codeFact],
  });
  store.retract(claim.id, "wrong module");
  assert.equal(store.viewFor("planner").length, 0);
  assert.equal(store.viewFor("reviewer").length, 0);
  assert.ok(store.events().some((event) => event.kind === "retract"));
});

test("snapshot round-trip preserves claims, statuses and events", () => {
  const store = new TrustedStateStore();
  store.propose({
    subject: "api",
    predicate: "returns",
    value: "Lease",
    source: source("implementer"),
    evidence: [testEvidence],
  });
  const restored = TrustedStateStore.fromSnapshot(
    JSON.parse(JSON.stringify(store.snapshot())),
  );
  assert.equal(restored.viewFor("planner").length, 1);
  assert.equal(restored.events().length, store.events().length);
});

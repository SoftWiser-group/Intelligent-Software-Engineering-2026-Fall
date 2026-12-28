import { test } from "node:test";
import assert from "node:assert/strict";
import { TrustedStateStore } from "../dist/state/store.js";

const planner = { agent: "planner-1", role: "planner" };
const implementer = { agent: "implementer-1", role: "implementer" };
const modelAssertion = { kind: "model_assertion", ref: "planner note" };

function propose(store, value, extra = {}) {
  return store.propose({
    subject: "lease",
    predicate: "expiry",
    value,
    type: "fact",
    source: planner,
    evidence: [modelAssertion],
    ...extra,
  });
}

test("C1: without acceptance, a model assertion is stored as a verified fact", () => {
  const store = new TrustedStateStore(undefined, {
    checks: { acceptance: false },
  });
  const claim = propose(store, "delete");
  assert.equal(claim.type, "fact");
  assert.equal(claim.status, "verified");
});

test("A2: acceptance off but conflict on still surfaces contradictions", () => {
  const store = new TrustedStateStore(undefined, {
    checks: { acceptance: false },
  });
  const first = propose(store, "retain");
  const second = propose(store, "delete", { source: implementer });
  assert.equal(first.status, "verified");
  assert.equal(second.status, "disputed");
});

test("A3: conflict off lets both sides stay verified", () => {
  const store = new TrustedStateStore(undefined, {
    checks: { conflict: false },
  });
  const first = store.propose({
    subject: "lease",
    predicate: "expiry",
    value: "retain",
    source: planner,
    evidence: [{ kind: "user_requirement", ref: "brief.md#L10" }],
  });
  const second = store.propose({
    subject: "lease",
    predicate: "expiry",
    value: "delete",
    source: implementer,
    evidence: [{ kind: "user_requirement", ref: "brief.md#L12" }],
  });
  assert.equal(first.status, "verified");
  assert.equal(second.status, "verified");
  assert.equal(store.viewFor("reviewer").length, 2);
});

test("A4: permission off allows a high-risk delete without a license", () => {
  const store = new TrustedStateStore(undefined, {
    checks: { permission: false },
  });
  const decision = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "delete",
    path: "src/queue/lease.py",
  });
  assert.equal(decision.allowed, true);
  assert.equal(store.audit()[0].detail.enforced, false);
});

test("A5: recovery off keeps an expired claim visible", () => {
  const store = new TrustedStateStore(undefined, {
    checks: { recovery: false },
  });
  const claim = propose(store, "retain", {
    ttlSeconds: 60,
    evidence: [{ kind: "user_requirement", ref: "brief.md#L10" }],
  });
  const later = Date.parse(claim.createdAt) + 61_000;
  assert.equal(store.viewFor("planner", undefined, later).length, 1);
  const restored = TrustedStateStore.fromSnapshot(store.snapshot(), later, {
    checks: { recovery: false },
  });
  assert.equal(restored.get(claim.id).stale, undefined);
});

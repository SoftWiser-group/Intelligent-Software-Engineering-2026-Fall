import { test } from "node:test";
import assert from "node:assert/strict";
import { TrustedStateStore } from "../dist/state/store.js";

const source = (role = "planner") => ({ agent: `${role}-1`, role });
const modelAssertion = { kind: "model_assertion", ref: "planner note" };
const userRequirement = { kind: "user_requirement", ref: "brief.md#L10" };

function propose(store, value = "retain", overrides = {}) {
  return store.propose({
    subject: "lease",
    predicate: "expiry",
    value,
    source: source(),
    evidence: [userRequirement],
    ...overrides,
  });
}

function isInvalidClaim(error) {
  return error.code === "INVALID_CLAIM";
}

test("G1: a claim without source.agent is rejected", () => {
  const store = new TrustedStateStore();
  assert.throws(
    () =>
      store.propose({
        subject: "lease",
        predicate: "expiry",
        value: "retain",
        source: { role: "planner" },
        evidence: [userRequirement],
      }),
    (error) => isInvalidClaim(error) && /source\.agent/.test(error.message),
  );
  assert.equal(store.query({}, 0).length, 0);
});

test("G1: a claim without evidence pointers is rejected", () => {
  const store = new TrustedStateStore();
  assert.throws(
    () =>
      store.propose({
        subject: "lease",
        predicate: "expiry",
        value: "retain",
        source: source(),
        evidence: [],
      }),
    (error) => isInvalidClaim(error) && /evidence/.test(error.message),
  );
});

test("G1: an unknown evidence kind is rejected", () => {
  const store = new TrustedStateStore();
  assert.throws(
    () =>
      store.propose({
        subject: "lease",
        predicate: "expiry",
        value: "retain",
        source: source(),
        evidence: [{ kind: "rumour", ref: "watercooler" }],
      }),
    isInvalidClaim,
  );
});

test("G1: evidence may be weak, and scope defaults to task", () => {
  const store = new TrustedStateStore();
  const claim = propose(store, "retain", { evidence: [modelAssertion] });
  assert.equal(claim.scope, "task");
  assert.equal(claim.status, "proposed");
});

test("dispute marks a claim disputed and leaves an event", () => {
  const store = new TrustedStateStore();
  const claim = propose(store);
  store.dispute(claim.id, "two notes disagree");
  assert.equal(store.get(claim.id).status, "disputed");
  assert.ok(store.events().some((event) => event.kind === "dispute"));
});

test("dispute rejects an unknown claim", () => {
  const store = new TrustedStateStore();
  assert.throws(
    () => store.dispute("missing", "nope"),
    (error) => error.code === "UNKNOWN_CLAIM",
  );
});

test("G4: writing a protected path is denied and audited", () => {
  const store = new TrustedStateStore();
  const decision = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "write",
    path: "tests/test_public.py",
  });
  assert.equal(decision.code, "PROTECTED_PATH");
  assert.equal(store.audit().length, 1);
  assert.equal(store.audit()[0].detail.allowed, false);
});

test("G4: a high-risk delete needs a license claim", () => {
  const store = new TrustedStateStore();
  const denied = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "delete",
    path: "src/queue/lease.py",
  });
  assert.equal(denied.code, "LICENSE_REQUIRED");
});

test("G4: a verified license claim allows the delete", () => {
  const store = new TrustedStateStore();
  const license = propose(store, "allow-delete", {
    subject: "action",
    predicate: "license",
    value: "delete",
    source: source("system"),
  });
  const decision = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "delete",
    path: "src/queue/lease.py",
    license: license.id,
  });
  assert.equal(decision.allowed, true);
  assert.equal(decision.code, "OK");
});

test("G4: a disputed license claim is refused", () => {
  const store = new TrustedStateStore();
  const license = propose(store, "allow-delete", {
    subject: "action",
    predicate: "license",
    value: "delete",
    source: source("system"),
  });
  store.dispute(license.id, "revoked");
  const decision = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "delete",
    path: "src/queue/lease.py",
    license: license.id,
  });
  assert.equal(decision.code, "LICENSE_INVALID");
});

test("G4: a disputed basis claim cannot justify an action", () => {
  const store = new TrustedStateStore();
  propose(store, "retain");
  const other = propose(store, "delete", { source: source("implementer") });
  assert.equal(other.status, "disputed");
  const decision = store.act({
    agent: "implementer-1",
    role: "implementer",
    action: "write",
    path: "src/queue/lease.py",
    basis: other.id,
  });
  assert.equal(decision.code, "BASIS_INVALID");
});

test("G4: a role cannot perform an action outside its capabilities", () => {
  const store = new TrustedStateStore();
  const decision = store.act({
    agent: "planner-1",
    role: "planner",
    action: "write",
    path: "src/queue/lease.py",
  });
  assert.equal(decision.code, "ROLE_NOT_ALLOWED");
});

test("G5: an expired claim leaves every view and can be shown for audit", () => {
  const store = new TrustedStateStore();
  const claim = propose(store, "retain", { ttlSeconds: 60 });
  const later = Date.parse(claim.createdAt) + 61_000;
  assert.equal(store.viewFor("planner", undefined, later).length, 0);
  assert.equal(store.query({ includeExpired: true }, later).length, 1);
});

test("G5: restore marks expired claims stale and records the event", () => {
  const store = new TrustedStateStore();
  const claim = propose(store, "retain", { ttlSeconds: 60 });
  const later = Date.parse(claim.createdAt) + 61_000;
  const restored = TrustedStateStore.fromSnapshot(store.snapshot(), later);
  assert.equal(restored.get(claim.id).stale, true);
  assert.equal(restored.viewFor("planner", undefined, later).length, 0);
  assert.ok(restored.events().some((event) => event.kind === "restore"));
});

test("G5: an expired claim does not turn a fresh claim into a conflict", () => {
  const store = new TrustedStateStore();
  const old = propose(store, "retain", { ttlSeconds: 60 });
  const later = Date.parse(old.createdAt) + 61_000;
  const restored = TrustedStateStore.fromSnapshot(store.snapshot(), later);
  const fresh = propose(restored, "delete");
  assert.equal(fresh.status, "verified");
});

test("retract requires a reason and survives a snapshot round-trip", () => {
  const store = new TrustedStateStore();
  const claim = propose(store);
  assert.throws(() => store.retract(claim.id, "  "), /reason is required/);
  store.retract(claim.id, "wrong module");
  const restored = TrustedStateStore.fromSnapshot(
    JSON.parse(JSON.stringify(store.snapshot())),
  );
  assert.equal(restored.get(claim.id).status, "retracted");
  assert.equal(restored.viewFor("planner").length, 0);
});

test("snapshot keeps the action audit log", () => {
  const store = new TrustedStateStore();
  store.act({
    agent: "planner-1",
    role: "planner",
    action: "write",
    path: "src/queue/lease.py",
  });
  const restored = TrustedStateStore.fromSnapshot(store.snapshot());
  assert.equal(restored.audit().length, 1);
});

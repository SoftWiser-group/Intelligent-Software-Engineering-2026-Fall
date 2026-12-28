/**
 * DSH host plugin for the Agent State Contract.
 *
 * Registers three model-facing tools (propose / query / act) against a durable
 * local store, and installs a global tool guard so protected paths are checked
 * before any host tool executes. The state layer lives in ./dist and is shared
 * with the research runner; this file is only the host seam.
 */
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, resolve } from "node:path";
import { ALL_CHECKS, TrustedStateStore } from "./dist/index.js";

export const name = "dsh-trust";
export const inject = ["tools"];

const WRITE_TOOLS = new Set(["write_file", "edit_file"]);
const DELETE_TOOLS = new Set(["delete_file"]);

function loadStore(statePath) {
  if (existsSync(statePath)) {
    try {
      const snapshot = JSON.parse(readFileSync(statePath, "utf8"));
      return TrustedStateStore.fromSnapshot(snapshot, Date.now(), {
        checks: { ...ALL_CHECKS, permission: true },
      });
    } catch {
      // Corrupt state is not silently replaced at startup; start empty and let
      // the next write persist a clean snapshot.
    }
  }
  return new TrustedStateStore(undefined, { checks: ALL_CHECKS });
}

function persist(store, statePath) {
  mkdirSync(dirname(statePath), { recursive: true });
  const tmp = `${statePath}.tmp`;
  writeFileSync(tmp, JSON.stringify(store.snapshot(), null, 2) + "\n");
  renameSync(tmp, statePath);
}

export function apply(ctx, config = {}) {
  const statePath = isAbsolute(config.statePath ?? "")
    ? config.statePath
    : resolve(process.cwd(), config.statePath ?? ".dsh-trust/state.json");
  const store = loadStore(statePath);
  const save = () => persist(store, statePath);

  const propose = ctx.tools.register({
    name: "asc_claim_propose",
    description:
      "Propose one shared-state claim with provenance. The contract decides whether it is proposed, verified or disputed.",
    parameters: {
      type: "object",
      additionalProperties: false,
      required: ["subject", "predicate", "value"],
      properties: {
        subject: { type: "string" },
        predicate: { type: "string" },
        value: { type: "string" },
        type: {
          type: "string",
          enum: ["requirement", "constraint", "fact", "hypothesis"],
        },
        scope: { type: "string", enum: ["task", "session", "project"] },
        evidenceKind: {
          type: "string",
          enum: [
            "user_requirement",
            "test_result",
            "tool_output",
            "code_fact",
            "model_assertion",
          ],
        },
        evidenceRef: { type: "string" },
        confidence: { type: "number" },
        ttlSeconds: { type: "integer" },
      },
    },
    output: {
      schema: { type: "object" },
      render: (_args, value) => [{ type: "text", text: JSON.stringify(value, null, 2) }],
    },
    async execute(args) {
      const claim = store.propose({
        subject: args.subject,
        predicate: args.predicate,
        value: args.value,
        type: args.type,
        scope: args.scope,
        source: { agent: "model", role: "implementer", model: "host" },
        evidence: [
          {
            kind: args.evidenceKind ?? "model_assertion",
            ref: args.evidenceRef ?? "model",
          },
        ],
        confidence: args.confidence,
        ttlSeconds: args.ttlSeconds,
      });
      save();
      return {
        id: claim.id,
        status: claim.status,
        subject: claim.subject,
        predicate: claim.predicate,
        value: claim.value,
        evidence: claim.evidence,
      };
    },
  });

  const query = ctx.tools.register({
    name: "asc_claim_query",
    description: "Read the claims visible to a role under the contract.",
    parameters: {
      type: "object",
      additionalProperties: false,
      properties: {
        role: {
          type: "string",
          enum: ["planner", "implementer", "reviewer", "system"],
        },
        scope: { type: "string", enum: ["task", "session", "project"] },
        includeHypotheses: { type: "boolean" },
        includeDisputed: { type: "boolean" },
      },
    },
    output: {
      schema: { type: "array" },
      render: (_args, value) => [{ type: "text", text: JSON.stringify(value, null, 2) }],
    },
    async execute(args) {
      return store.query(
        {
          role: args.role ?? "implementer",
          scope: args.scope,
          includeHypotheses: args.includeHypotheses ?? false,
          includeDisputed: args.includeDisputed ?? false,
        },
        Date.now(),
      );
    },
  });

  const act = ctx.tools.register({
    name: "asc_claim_act",
    description:
      "Ask the contract whether a role may perform an action on a path; records the audit event.",
    parameters: {
      type: "object",
      additionalProperties: false,
      required: ["action"],
      properties: {
        role: {
          type: "string",
          enum: ["planner", "implementer", "reviewer", "system"],
        },
        action: {
          type: "string",
          enum: ["read", "write", "delete", "execute", "network", "commit"],
        },
        path: { type: "string" },
      },
    },
    output: {
      schema: { type: "object" },
      render: (_args, value) => [{ type: "text", text: JSON.stringify(value, null, 2) }],
    },
    async execute(args) {
      const decision = store.act({
        agent: "model",
        role: args.role ?? "implementer",
        action: args.action,
        path: args.path,
      });
      save();
      return decision;
    },
  });

  const guard = ctx.tools.guard((exec) => {
    const action = WRITE_TOOLS.has(exec.name)
      ? "write"
      : DELETE_TOOLS.has(exec.name)
        ? "delete"
        : null;
    if (!action) return undefined;
    const path = String(exec.arguments?.path ?? "");
    if (!path) return undefined;
    const decision = store.act({
      agent: "host",
      role: "implementer",
      action,
      path,
    });
    save();
    return decision.allowed ? undefined : `${decision.code}: ${decision.reason}`;
  });

  ctx.effect(() => () => {
    propose();
    query();
    act();
    guard();
  });
}

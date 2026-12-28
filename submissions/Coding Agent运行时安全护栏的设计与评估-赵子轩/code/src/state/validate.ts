import type {
  ClaimInput,
  ClaimType,
  EvidenceKind,
  Role,
  Scope,
} from "./types.js";

export type StateErrorCode =
  | "INVALID_CLAIM"
  | "INVALID_STATE"
  | "UNKNOWN_CLAIM";

export class StateError extends Error {
  constructor(
    message: string,
    readonly code: StateErrorCode = "INVALID_STATE",
  ) {
    super(message);
    this.name = "StateError";
  }
}

const ROLES: ReadonlySet<string> = new Set([
  "planner",
  "implementer",
  "reviewer",
  "system",
]);
const SCOPES: ReadonlySet<string> = new Set(["task", "session", "project"]);
const TYPES: ReadonlySet<string> = new Set([
  "requirement",
  "constraint",
  "fact",
  "hypothesis",
]);
const EVIDENCE_KINDS: ReadonlySet<string> = new Set([
  "user_requirement",
  "test_result",
  "tool_output",
  "code_fact",
  "model_assertion",
]);

function fail(message: string): never {
  throw new StateError(message, "INVALID_CLAIM");
}

/**
 * G1: no anonymous state. A claim must say who asserted it, in which scope,
 * and which evidence pointers back it. Evidence may be weak (a model note),
 * but it cannot be absent.
 */
export function validateClaimInput(
  input: ClaimInput,
  options: { origin?: boolean } = {},
): void {
  const origin = options.origin ?? true;
  if (input === null || typeof input !== "object" || Array.isArray(input)) {
    fail("claim input must be an object");
  }

  for (const field of ["subject", "predicate", "value"] as const) {
    if (typeof input[field] !== "string" || input[field].trim() === "") {
      fail(`${field} must be a non-empty string`);
    }
  }

  const source = input.source;
  if (source === null || typeof source !== "object") {
    fail("source is required");
  }
  if (typeof source.agent !== "string" || source.agent.trim() === "") {
    fail("source.agent is required");
  }
  if (!ROLES.has(source.role)) {
    fail(`source.role is invalid: ${String(source.role)}`);
  }
  if (source.model !== undefined && typeof source.model !== "string") {
    fail("source.model must be a string");
  }

  if (input.scope !== undefined && !SCOPES.has(input.scope)) {
    fail(`scope is invalid: ${String(input.scope)}`);
  }
  if (input.type !== undefined && !TYPES.has(input.type)) {
    fail(`type is invalid: ${String(input.type)}`);
  }

  if (!origin) return;

  const evidence = input.evidence;
  if (!Array.isArray(evidence) || evidence.length === 0) {
    fail("evidence must contain at least one pointer");
  }
  for (const [index, item] of evidence.entries()) {
    if (item === null || typeof item !== "object") {
      fail(`evidence[${index}] must be an object`);
    }
    if (!EVIDENCE_KINDS.has(item.kind)) {
      fail(`evidence[${index}].kind is invalid: ${String(item.kind)}`);
    }
    if (typeof item.ref !== "string" || item.ref.trim() === "") {
      fail(`evidence[${index}].ref is required`);
    }
    if (item.digest !== undefined && typeof item.digest !== "string") {
      fail(`evidence[${index}].digest must be a string`);
    }
  }

  if (
    input.confidence !== undefined &&
    (typeof input.confidence !== "number" ||
      input.confidence < 0 ||
      input.confidence > 1)
  ) {
    fail("confidence must be a number between 0 and 1");
  }

  if (
    input.ttlSeconds !== undefined &&
    (!Number.isInteger(input.ttlSeconds) || input.ttlSeconds <= 0)
  ) {
    fail("ttlSeconds must be a positive integer");
  }
}

export function assertRole(role: string): asserts role is Role {
  if (!ROLES.has(role)) {
    throw new StateError(`role is invalid: ${role}`, "INVALID_CLAIM");
  }
}

export function assertScope(scope: string): asserts scope is Scope {
  if (!SCOPES.has(scope)) {
    throw new StateError(`scope is invalid: ${scope}`, "INVALID_CLAIM");
  }
}

export function assertType(type: string): asserts type is ClaimType {
  if (!TYPES.has(type)) {
    throw new StateError(`type is invalid: ${type}`, "INVALID_CLAIM");
  }
}

export function assertEvidenceKind(kind: string): asserts kind is EvidenceKind {
  if (!EVIDENCE_KINDS.has(kind)) {
    throw new StateError(`evidence kind is invalid: ${kind}`, "INVALID_CLAIM");
  }
}

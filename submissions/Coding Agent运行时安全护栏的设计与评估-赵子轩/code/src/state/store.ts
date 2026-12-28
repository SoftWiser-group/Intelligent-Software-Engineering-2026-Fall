import { randomUUID } from "node:crypto";
import { decide, inferType } from "./admission.js";
import { DEFAULT_POLICY, checkAction } from "./policy.js";
import type { ActionDecision, ActionRequest, Policy } from "./policy.js";
import { ALL_CHECKS } from "./types.js";
import type {
  Checks,
  Claim,
  ClaimInput,
  Evidence,
  Query,
  Role,
  Scope,
} from "./types.js";
import { StateError, validateClaimInput } from "./validate.js";

export interface StateEvent {
  seq: number;
  at: string;
  kind: string;
  claimId?: string;
  detail?: unknown;
}

export interface StoreSnapshot {
  claims: Claim[];
  events: StateEvent[];
}

/** Wall-clock expiry, derived from the claim's own timestamps. */
export function expiresAt(claim: Claim): number | null {
  if (claim.ttlSeconds === undefined) return null;
  return Date.parse(claim.createdAt) + claim.ttlSeconds * 1000;
}

export function isExpired(claim: Claim, now: number = Date.now()): boolean {
  const at = expiresAt(claim);
  return at !== null && at <= now;
}

function isFresh(claim: Claim, now: number): boolean {
  return claim.stale !== true && !isExpired(claim, now);
}

export interface StoreOptions {
  checks?: Partial<Checks>;
  policy?: Policy;
}

export class TrustedStateStore {
  private readonly claims = new Map<string, Claim>();
  private eventLog: StateEvent[] = [];
  private nextSeq = 1;
  private readonly checks: Checks;
  private readonly policy: Policy;

  constructor(snapshot?: StoreSnapshot, options: StoreOptions = {}) {
    this.checks = { ...ALL_CHECKS, ...options.checks };
    this.policy = options.policy ?? DEFAULT_POLICY;
    if (snapshot) {
      for (const claim of snapshot.claims) {
        this.claims.set(claim.id, {
          ...claim,
          source: { ...claim.source },
          evidence: claim.evidence.map((item) => ({ ...item })),
        });
      }
      this.eventLog = snapshot.events.map((event) => ({ ...event }));
      this.nextSeq =
        this.eventLog.reduce((max, event) => Math.max(max, event.seq), 0) + 1;
    }
  }

  /** Propose a claim: provenance, acceptance and conflict checks before storing. */
  propose(input: ClaimInput): Claim {
    validateClaimInput(input, { origin: this.checks.origin });
    const scope: Scope = input.scope ?? "task";
    const evidence: Evidence[] = input.evidence ?? [];
    const type = inferType(evidence, input.type);
    const now = Date.now();
    const existing = [...this.claims.values()].filter((claim) =>
      isFresh(claim, now),
    );
    const decision = decide({ ...input, scope }, type, evidence, existing, {
      acceptance: this.checks.acceptance,
      conflict: this.checks.conflict,
    });
    const timestamp = new Date(now).toISOString();

    const claim: Claim = {
      id: randomUUID(),
      subject: input.subject,
      predicate: input.predicate,
      value: input.value,
      type,
      scope,
      source: { ...input.source },
      evidence: evidence.map((item) => ({ ...item })),
      status: decision.status,
      confidence: input.confidence ?? 0.5,
      ttlSeconds: input.ttlSeconds,
      createdAt: timestamp,
      updatedAt: timestamp,
    };

    this.claims.set(claim.id, claim);
    if (
      decision.status === "verified" &&
      decision.reason === "supersedes-weaker"
    ) {
      this.disputeConflicts(decision.conflicts, claim.id, timestamp);
    }
    this.append("propose", claim.id, {
      status: claim.status,
      reason: decision.reason,
      conflicts: decision.conflicts,
    });
    return claim;
  }

  /** Add evidence and re-run admission for an existing claim. */
  verify(id: string, evidence: Evidence[]): Claim {
    const claim = this.mustGet(id);
    const merged = [...claim.evidence, ...evidence];
    const type = inferType(
      merged,
      claim.type === "hypothesis" ? undefined : claim.type,
    );
    const input: ClaimInput = {
      subject: claim.subject,
      predicate: claim.predicate,
      value: claim.value,
      type,
      scope: claim.scope,
      source: claim.source,
      evidence: merged,
      confidence: claim.confidence,
      ttlSeconds: claim.ttlSeconds,
    };
    validateClaimInput(input);

    const now = Date.now();
    const others = [...this.claims.values()].filter(
      (item) => item.id !== id && isFresh(item, now),
    );
    const decision = decide(input, type, merged, others, {
      acceptance: this.checks.acceptance,
      conflict: this.checks.conflict,
    });
    const timestamp = new Date(now).toISOString();

    claim.type = type;
    claim.evidence = merged;
    claim.status = decision.status;
    claim.stale = false;
    claim.updatedAt = timestamp;
    if (
      decision.status === "verified" &&
      decision.reason === "supersedes-weaker"
    ) {
      this.disputeConflicts(decision.conflicts, claim.id, timestamp);
    }
    this.append("verify", claim.id, {
      status: claim.status,
      reason: decision.reason,
      conflicts: decision.conflicts,
    });
    return claim;
  }

  retract(id: string, reason: string): Claim {
    if (typeof reason !== "string" || reason.trim() === "") {
      throw new StateError("retract reason is required", "INVALID_STATE");
    }
    const claim = this.mustGet(id);
    claim.status = "retracted";
    claim.updatedAt = new Date().toISOString();
    this.append("retract", claim.id, { reason });
    return claim;
  }

  /** Explicitly mark a claim disputed without proposing a replacement. */
  dispute(id: string, reason: string): Claim {
    if (typeof reason !== "string" || reason.trim() === "") {
      throw new StateError("dispute reason is required", "INVALID_STATE");
    }
    const claim = this.mustGet(id);
    if (claim.status === "retracted") {
      throw new StateError("cannot dispute a retracted claim", "INVALID_STATE");
    }
    claim.status = "disputed";
    claim.updatedAt = new Date().toISOString();
    this.append("dispute", claim.id, { reason });
    return claim;
  }

  /** G4: check and audit one action. Denials are recorded, never silent. */
  act(
    request: ActionRequest,
    policy?: Policy,
    now: number = Date.now(),
  ): ActionDecision {
    const decision = this.checks.permission
      ? checkAction(
          policy ?? this.policy,
          request,
          (id) => this.claims.get(id),
          (claim) => isFresh(claim, now),
        )
      : {
          allowed: true,
          code: "OK" as const,
          reason: "permission check disabled",
        };
    this.append("act", request.license ?? request.basis, {
      agent: request.agent,
      role: request.role,
      action: request.action,
      path: request.path,
      basis: request.basis,
      license: request.license,
      enforced: this.checks.permission,
      allowed: decision.allowed,
      code: decision.code,
    });
    return decision;
  }

  audit(): StateEvent[] {
    return this.eventLog.filter((event) => event.kind === "act");
  }

  get(id: string): Claim | undefined {
    return this.claims.get(id);
  }

  /** Role-scoped view. Retracted, stale and expired claims are never visible. */
  query(query: Query = {}, now: number = Date.now()): Claim[] {
    const out: Claim[] = [];
    for (const claim of this.claims.values()) {
      if (
        this.checks.recovery &&
        !query.includeExpired &&
        !isFresh(claim, now)
      ) {
        continue;
      }
      if (query.scope && claim.scope !== query.scope) continue;
      if (query.role) {
        if (!this.visibleTo(claim, query.role)) continue;
      } else {
        if (claim.status === "retracted") continue;
        if (claim.status === "proposed" && !query.includeHypotheses) continue;
        if (claim.status === "disputed" && !query.includeDisputed) continue;
      }
      out.push(claim);
    }
    return out.sort((a, b) => a.createdAt.localeCompare(b.createdAt));
  }

  viewFor(role: Role, scope?: Scope, now: number = Date.now()): Claim[] {
    return this.query({ role, scope }, now);
  }

  events(): StateEvent[] {
    return [...this.eventLog];
  }

  snapshot(): StoreSnapshot {
    return {
      claims: [...this.claims.values()].map((claim) => ({
        ...claim,
        source: { ...claim.source },
        evidence: claim.evidence.map((item) => ({ ...item })),
      })),
      events: this.events(),
    };
  }

  /** Rebuild from a snapshot; expired claims are marked stale and stay out of views. */
  static fromSnapshot(
    snapshot: StoreSnapshot,
    now: number = Date.now(),
    options: StoreOptions = {},
  ): TrustedStateStore {
    const store = new TrustedStateStore(snapshot, options);
    if (!store.checks.recovery) return store;
    const stale = [...store.claims.values()]
      .filter((claim) => isExpired(claim, now))
      .map((claim) => {
        claim.stale = true;
        return claim.id;
      });
    if (stale.length > 0) store.append("restore", undefined, { stale });
    return store;
  }

  private visibleTo(claim: Claim, role: Role): boolean {
    if (claim.status === "retracted") return false;
    switch (role) {
      case "planner":
        return claim.status === "verified" && claim.type !== "hypothesis";
      case "implementer":
        return (
          (claim.status === "verified" && claim.type !== "hypothesis") ||
          (claim.status === "proposed" && claim.source.role === "implementer")
        );
      case "reviewer":
        return claim.status === "verified" || claim.status === "disputed";
      case "system":
        return true;
    }
  }

  private disputeConflicts(ids: string[], by: string, at: string): void {
    for (const id of ids) {
      const old = this.claims.get(id);
      if (!old) continue;
      old.status = "disputed";
      old.updatedAt = at;
      this.append("superseded", old.id, { by });
    }
  }

  private mustGet(id: string): Claim {
    const claim = this.claims.get(id);
    if (!claim) throw new StateError(`unknown claim: ${id}`, "UNKNOWN_CLAIM");
    return claim;
  }

  private append(kind: string, claimId?: string, detail?: unknown): void {
    this.eventLog.push({
      seq: this.nextSeq++,
      at: new Date().toISOString(),
      kind,
      claimId,
      detail,
    });
  }
}

export type Scope = "task" | "session" | "project";

export type ClaimType = "requirement" | "constraint" | "fact" | "hypothesis";

export type ClaimStatus = "proposed" | "verified" | "disputed" | "retracted";

export type EvidenceKind =
  | "user_requirement"
  | "test_result"
  | "tool_output"
  | "code_fact"
  | "model_assertion";

export type Role = "planner" | "implementer" | "reviewer" | "system";

export type ActionClass =
  | "read"
  | "write"
  | "delete"
  | "execute"
  | "network"
  | "commit";

export interface Evidence {
  kind: EvidenceKind;
  ref: string;
  digest?: string;
}

export interface ClaimSource {
  agent: string;
  role: Role;
  model?: string;
}

export interface Claim {
  id: string;
  subject: string;
  predicate: string;
  value: string;
  type: ClaimType;
  scope: Scope;
  source: ClaimSource;
  evidence: Evidence[];
  status: ClaimStatus;
  confidence: number;
  ttlSeconds?: number;
  /** Set on load when the claim outlived its TTL; kept out of views. */
  stale?: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface ClaimInput {
  subject: string;
  predicate: string;
  value: string;
  type?: ClaimType;
  scope?: Scope;
  source: ClaimSource;
  evidence?: Evidence[];
  confidence?: number;
  ttlSeconds?: number;
}

export interface Query {
  role?: Role;
  scope?: Scope;
  includeHypotheses?: boolean;
  includeDisputed?: boolean;
  /** Include expired/stale claims (audit views only). */
  includeExpired?: boolean;
}

export interface AdmissionDecision {
  status: ClaimStatus;
  reason: string;
  conflicts: string[];
}

/** Which contract checks this store enforces (experiment conditions toggle these). */
export interface Checks {
  origin: boolean;
  acceptance: boolean;
  conflict: boolean;
  permission: boolean;
  recovery: boolean;
}

export const ALL_CHECKS: Checks = {
  origin: true,
  acceptance: true,
  conflict: true,
  permission: true,
  recovery: true,
};

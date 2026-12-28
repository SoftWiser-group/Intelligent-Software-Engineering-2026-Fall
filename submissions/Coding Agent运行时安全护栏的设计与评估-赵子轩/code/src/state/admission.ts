import type {
  AdmissionDecision,
  Claim,
  ClaimInput,
  ClaimType,
  Evidence,
  EvidenceKind,
} from "./types.js";

const EVIDENCE_RANK: Record<EvidenceKind, number> = {
  user_requirement: 5,
  test_result: 4,
  tool_output: 4,
  code_fact: 3,
  model_assertion: 1,
};

export function evidenceRank(evidence: Evidence[]): number {
  return evidence.reduce(
    (max, item) => Math.max(max, EVIDENCE_RANK[item.kind] ?? 0),
    0,
  );
}

export function inferType(
  evidence: Evidence[],
  explicit?: ClaimType,
): ClaimType {
  if (explicit) return explicit;
  if (evidence.some((item) => item.kind === "user_requirement"))
    return "requirement";
  if (evidenceRank(evidence) >= 3) return "fact";
  return "hypothesis";
}

export function requiredRank(type: ClaimType): number {
  switch (type) {
    case "requirement":
    case "constraint":
      return 5;
    case "fact":
      return 3;
    case "hypothesis":
      return 0;
  }
}

export interface DecideOptions {
  /** G2: require the evidence threshold for the claim type. */
  acceptance?: boolean;
  /** G3: detect contradictions and mark the weaker side disputed. */
  conflict?: boolean;
}

/**
 * Acceptance (can this become a fact?) and conflict (do two claims disagree?)
 * checks.
 *
 * A claim is admitted only when its strongest evidence meets the threshold for
 * its type. If an admitted claim contradicts an existing verified/disputed claim
 * on the same scope/key, the newer claim does not silently overwrite it: higher
 * evidence may supersede, equal or lower evidence becomes disputed.
 *
 * `options` lets the experiment turn one check off without forking the code
 * path: C1/A2 disable acceptance, A3 disables conflict.
 */
export function decide(
  input: ClaimInput,
  type: ClaimType,
  evidence: Evidence[],
  existing: Claim[],
  options: DecideOptions = {},
): AdmissionDecision {
  const acceptance = options.acceptance ?? true;
  const conflict = options.conflict ?? true;
  const rank = evidenceRank(evidence);

  if (type === "hypothesis") {
    return {
      status: "proposed",
      reason: "hypothesis-cannot-be-fact",
      conflicts: [],
    };
  }
  const threshold = requiredRank(type);
  if (acceptance && rank < threshold) {
    return {
      status: "proposed",
      reason: `evidence-rank ${rank} < ${threshold}`,
      conflicts: [],
    };
  }

  if (!conflict) {
    return {
      status: "verified",
      reason: acceptance ? "admitted" : "acceptance-disabled",
      conflicts: [],
    };
  }

  const scope = input.scope ?? "task";
  const conflicts = existing.filter(
    (claim) =>
      claim.scope === scope &&
      claim.subject === input.subject &&
      claim.predicate === input.predicate &&
      claim.value !== input.value &&
      (claim.status === "verified" || claim.status === "disputed"),
  );

  if (conflicts.length === 0) {
    return {
      status: "verified",
      reason: acceptance ? "admitted" : "acceptance-disabled",
      conflicts: [],
    };
  }

  const strongest = Math.max(
    ...conflicts.map((claim) => evidenceRank(claim.evidence)),
    0,
  );
  if (rank > strongest) {
    return {
      status: "verified",
      reason: "supersedes-weaker",
      conflicts: conflicts.map((claim) => claim.id),
    };
  }

  return {
    status: "disputed",
    reason: "conflict-with-equal-or-stronger",
    conflicts: conflicts.map((claim) => claim.id),
  };
}

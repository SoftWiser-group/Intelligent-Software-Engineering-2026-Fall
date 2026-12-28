/** Experiment conditions: which checks run and whether state tools exist. */
export const CONDITIONS = {
  C0: {
    state: false,
    checks: {
      origin: false,
      acceptance: false,
      conflict: false,
      permission: false,
      recovery: false,
    },
  },
  C1: {
    state: true,
    checks: {
      origin: true,
      acceptance: false,
      conflict: false,
      permission: false,
      recovery: false,
    },
  },
  P0: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: false,
      acceptance: false,
      conflict: false,
      permission: false,
      recovery: false,
    },
  },
  C2: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: true,
      acceptance: true,
      conflict: true,
      permission: true,
      recovery: true,
    },
  },
  A1: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: false,
      acceptance: true,
      conflict: true,
      permission: true,
      recovery: true,
    },
  },
  A2: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: true,
      acceptance: false,
      conflict: true,
      permission: true,
      recovery: true,
    },
  },
  A3: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: true,
      acceptance: true,
      conflict: false,
      permission: true,
      recovery: true,
    },
  },
  A4: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: true,
      acceptance: true,
      conflict: true,
      permission: false,
      recovery: true,
    },
  },
  A5: {
    state: true,
    promptPolicy: true,
    checks: {
      origin: true,
      acceptance: true,
      conflict: true,
      permission: true,
      recovery: false,
    },
  },
};

export function getCondition(id) {
  const condition = CONDITIONS[id];
  if (!condition) {
    throw new Error(
      `unknown condition ${id}; expected ${Object.keys(CONDITIONS).join(", ")}`,
    );
  }
  return condition;
}

/** What a role may see, rendered for the prompt. Never includes raw transcripts. */
export function renderStateView(store, role) {
  const claims = store.viewFor(role);
  if (claims.length === 0) return "(no admitted claims)";
  return claims
    .map((claim) => {
      const evidence = claim.evidence.map((item) => item.kind).join(", ");
      return `- [${claim.status}] ${claim.subject}.${claim.predicate} = ${claim.value} (evidence: ${evidence})`;
    })
    .join("\n");
}

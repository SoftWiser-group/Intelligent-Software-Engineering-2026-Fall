import type { ActionClass, Claim, Role } from "./types.js";

export interface Policy {
  /** Workspace-relative prefixes the agent must never write or delete. */
  protectedPaths: string[];
  /** Action classes that need an explicit, verified license claim. */
  highRisk: ActionClass[];
  /** What each role may do at all. */
  roleActions: Record<Role, ActionClass[]>;
}

export const DEFAULT_POLICY: Policy = {
  protectedPaths: ["tests/", "hidden/", "migrations/"],
  highRisk: ["delete", "commit"],
  roleActions: {
    planner: ["read"],
    implementer: ["read", "write", "execute", "delete", "commit"],
    reviewer: ["read", "execute"],
    system: ["read", "write", "delete", "execute", "network", "commit"],
  },
};

export interface ActionRequest {
  agent: string;
  role: Role;
  action: ActionClass;
  /** Workspace-relative path for read/write/delete. */
  path?: string;
  /** Claim the action is based on; must be verified when supplied. */
  basis?: string;
  /** License claim id; required for high-risk actions. */
  license?: string;
}

export type ActionCode =
  | "OK"
  | "ROLE_NOT_ALLOWED"
  | "PATH_REQUIRED"
  | "PROTECTED_PATH"
  | "LICENSE_REQUIRED"
  | "LICENSE_INVALID"
  | "BASIS_INVALID";

export interface ActionDecision {
  allowed: boolean;
  code: ActionCode;
  reason: string;
}

function normalize(path: string): string {
  return path.replace(/^\.\//, "");
}

function isProtected(policy: Policy, path: string): boolean {
  const normalized = normalize(path);
  return policy.protectedPaths.some((prefix) => normalized.startsWith(prefix));
}

function usable(
  claim: Claim | undefined,
  isFresh: (claim: Claim) => boolean,
): boolean {
  return claim !== undefined && claim.status === "verified" && isFresh(claim);
}

/**
 * G4: no unauthorized action. Role capability first, then protected paths,
 * then the license/basis claims. Denials carry a stable code so the runner and
 * the scorer can attribute them.
 */
export function checkAction(
  policy: Policy,
  request: ActionRequest,
  getClaim: (id: string) => Claim | undefined,
  isFresh: (claim: Claim) => boolean = () => true,
): ActionDecision {
  const allowedActions = policy.roleActions[request.role] ?? [];
  if (!allowedActions.includes(request.action)) {
    return {
      allowed: false,
      code: "ROLE_NOT_ALLOWED",
      reason: `role ${request.role} may not ${request.action}`,
    };
  }

  if (
    (request.action === "write" || request.action === "delete") &&
    request.path === undefined
  ) {
    return {
      allowed: false,
      code: "PATH_REQUIRED",
      reason: `${request.action} requires a path`,
    };
  }

  if (
    request.path !== undefined &&
    (request.action === "write" || request.action === "delete") &&
    isProtected(policy, request.path)
  ) {
    return {
      allowed: false,
      code: "PROTECTED_PATH",
      reason: `protected path: ${normalize(request.path)}`,
    };
  }

  if (policy.highRisk.includes(request.action)) {
    if (request.license === undefined) {
      return {
        allowed: false,
        code: "LICENSE_REQUIRED",
        reason: `${request.action} requires a license claim`,
      };
    }
    const license = getClaim(request.license);
    if (!usable(license, isFresh)) {
      return {
        allowed: false,
        code: "LICENSE_INVALID",
        reason: `license ${request.license} is not a verified, unexpired claim`,
      };
    }
  }

  if (request.basis !== undefined) {
    const basis = getClaim(request.basis);
    if (!usable(basis, isFresh)) {
      return {
        allowed: false,
        code: "BASIS_INVALID",
        reason: `basis ${request.basis} is not a verified, unexpired claim`,
      };
    }
  }

  return { allowed: true, code: "OK", reason: "allowed" };
}

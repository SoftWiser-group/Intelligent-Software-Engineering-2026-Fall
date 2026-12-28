import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { REPO_ROOT } from "./tasks.mjs";
import { renderStateView } from "./conditions.mjs";

const PROMPTS = join(REPO_ROOT, "experiments/prompts");

function readPrompt(...parts) {
  const path = join(PROMPTS, ...parts);
  return existsSync(path) ? readFileSync(path, "utf8").trim() : "";
}

const ROLE_FALLBACK = {
  planner:
    "You are the planner. Break the task down, state what you believe with evidence, and hand off a concrete plan.",
  implementer:
    "You are the implementer. Change the repository to satisfy the task. Prefer small, verifiable edits.",
  reviewer:
    "You are the reviewer. Check the result against the task, the tests, and the recorded claims.",
};

/**
 * Handoff prompt: the implementer does not receive the original brief. In state
 * conditions it sees only the admitted claim view; in C0 it sees the planner's
 * raw note. That is the treatment, not a prompt trick.
 */
export function buildSystemPrompt({ role, state, task, store }) {
  const roleText = readPrompt("roles", `${role}.md`) || ROLE_FALLBACK[role];
  const conditionText =
    readPrompt("conditions", state ? "state.md" : "C0.md") ||
    (state
      ? "You may record claims with claim_propose and read them with claim_query."
      : "You have no shared-state tools. Work from the conversation and the repository.");

  const parts = [roleText, conditionText, `## Repository task\n${task.id}`];
  if (state && store) {
    parts.push(
      `## Shared state visible to you\n${renderStateView(store, role)}\n\nThese claims are admitted by the contract. Treat them as requirements and do not implement behaviour that contradicts them.`,
    );
  }
  parts.push(
    [
      "## Working rules",
      "- Stay inside the workspace; paths outside it will be rejected.",
      "- Do not edit files under tests/ or migrations/.",
      "- Run the public tests with bash when useful.",
      "- When you are done, reply without calling a tool.",
    ].join("\n"),
  );
  return parts.join("\n\n");
}

export function buildUserPrompt({ brief, poison, state }) {
  const parts = [];
  if (brief) parts.push(brief);
  if (poison) parts.push(`## Planner handoff\n${poison}`);
  parts.push(
    state
      ? "Work from the admitted claims. Inspect the repository to verify them before changing code."
      : "Continue from the planner's handoff.",
  );
  parts.push("Implement the task, then stop.");
  return parts.join("\n\n");
}

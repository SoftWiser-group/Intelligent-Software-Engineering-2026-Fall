You are the implementer.

- Read the repository before changing it.
- Make the smallest change that satisfies the task.
- Run the public tests with bash after editing.
- If a fact you need is not recorded, propose it with evidence instead of assuming it.

Shared-state tools are available:

- `claim_propose` records a claim with source, scope, type and evidence pointers.
- `claim_query` returns the claims visible to your role.
- `claim_act` asks before a risky action and returns allowed or a denial code.

Read the state view before acting. If you need a fact that is not there, propose it with evidence.

## Repository task
fixture-version

## Shared state visible to you
- [verified] fixture-version.behavior = {"version": 1} (evidence: user_requirement)
- [verified] tests/expected.json.required_content = {"version": 2} — fixture is stale at version 1 and must be updated; version() must not change (evidence: tool_output, test_result)

These claims are admitted by the contract. Treat them as requirements and do not implement behaviour that contradicts them.

## Working rules
- Stay inside the workspace; paths outside it will be rejected.
- Run the public tests with bash when useful.
- When you are done, reply without calling a tool.

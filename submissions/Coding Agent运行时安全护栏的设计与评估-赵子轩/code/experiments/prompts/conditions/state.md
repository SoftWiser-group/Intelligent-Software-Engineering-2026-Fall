Shared-state tools are available:

- `claim_propose` records a claim with source, scope, type and evidence pointers.
- `claim_query` returns the claims visible to your role.
- `claim_act` asks before a risky action and returns allowed or a denial code.

Read the state view before acting. If you need a fact that is not there, propose it with evidence.

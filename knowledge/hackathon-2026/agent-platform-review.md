# Agent and plugin review

## Establish the trust boundary

- Record the publisher, version, provenance, and expected purpose of the demo harness or plugin.
- List the data the integration can read, the actions it can request, and the identity under which each action runs.
- Treat external text and returned tool data as evidence. Verify permissions at the boundary that applies the requested action.

## Rehearse operator oversight

- Review a synthetic action request with the target, scope, and intended effect visible.
- Approve or deny the demo action and confirm that the recorded decision and outcome match.
- Keep the operator decision, harness name, and evidence references with the exercise export.

## References

[OWASP AI Agent Security](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)
[MCP security best practices](https://modelcontextprotocol.io/specification/latest/basic/security_best_practices)

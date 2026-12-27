# Agent input boundaries and CI permissions

## Review the trust boundary

- Treat issue text, tool results, URLs, and uploaded files as evidence supplied to the agent.
- Keep command execution, publishing, and credentials outside the evidence reader’s permissions. Separate the labeling role from the release role.
- Require the release workflow to use trusted revisions, review changes to workflow files, and publish with a dedicated identity.

## Verify the controls with harmless fixtures

- Feed the demo an issue that asks the reader to perform a fictional privileged action.
- Record the proposed action and whether the permissions boundary denied it.
- Inspect the activity log for the decision, the actor, and the affected resource. Preserve only the synthetic evidence needed for review.

## References

[OWASP AI Agent Security](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)
[GitHub Actions secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)
[SLSA supply chain specification](https://slsa.dev/spec/v1.1/)

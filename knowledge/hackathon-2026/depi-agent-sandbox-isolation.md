# Codex case study · agent sandbox and runner isolation

The Codex disclosure shows why a release system should still protect credentials and outputs if a constrained agent task exceeds its intended boundary.

## Defensive review
- Inventory runner identities, mounted paths, inherited variables, and permitted destinations.
- Compare the agent environment with the publishing environment and document shared resources.
- Verify denial of a harmless synthetic request to access a mock release resource.
- Confirm the decision appears in audit records with timestamp and actor.

## Evidence to retain

An isolation review with a denial event and an owner for any inherited access.

## References

[DEPI research on the Codex release pipeline](https://depi.security/blog/20261111-backdooring-codex/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

# Codex case study · agent and release boundaries

DEPI reported a chain that crossed from issue automation into the release pipeline. Review whether your own architecture prevents untrusted input from gaining release authority.

## Defensive review
- Map where issue text enters the agent and which identity handles it.
- Verify the issue workflow has no publishing credentials or authority to change release inputs.
- Confirm the release workflow resolves reviewed source independently.
- Record the owner and evidence for each boundary.

## Evidence to retain

A trust-boundary map and documented checks for the agent, build, and publishing identities.

## References

[DEPI research on the Codex release pipeline](https://depi.security/blog/20261111-backdooring-codex/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

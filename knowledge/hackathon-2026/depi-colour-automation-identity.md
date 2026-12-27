# Colour case study · automation identity and approvals

DEPI reported an incident in which workflow trust depended on actor checks. Review whether elevated rights depend on authenticated identities and approved revisions.

## Defensive review
- Identify the principals allowed to request privileged workflow actions.
- Verify authorization uses trusted identity attributes and approved revisions.
- Review the minimum permissions granted to each privileged workflow.
- Record who can approve exceptions and how those decisions are logged.

## Evidence to retain

A record of trusted automation identities and their approved permissions.

## References

[DEPI research on the colour package workflow](https://depi.security/blog/20260402-img-colour-supply-chain-hack/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

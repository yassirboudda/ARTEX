# Rollup case study · release revision integrity

DEPI reported a gap between workflow approval and the inputs used later. Verify that release approvals bind to a specific reviewed revision.

## Defensive review
- Record the immutable source revision approved for publication.
- Check that build, artifact verification, and publishing use that revision.
- Verify that changing the proposed revision invalidates prior approval.
- Retain the revision and artifact digest in the release evidence.

## Evidence to retain

An approval record tied to the exact source revision and published artifact.

## References

[DEPI research on Rollup release workflows](https://depi.security/blog/20260317-one-label-away-from-80m-install-per-week/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

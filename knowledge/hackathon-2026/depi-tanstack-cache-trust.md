# TanStack case study · build cache trust

DEPI reported an incident involving trust in reused build state. Inventory which workflows create and consume caches used by release builds.

## Defensive review
- List release cache producers and consumers with their trust levels.
- Verify untrusted jobs cannot write cache state restored by a publisher.
- Confirm release-critical outputs can be reproduced from clean build inputs.
- Record how incident responders invalidate suspect shared state.

## Evidence to retain

A cache trust matrix and a clean-build verification record.

## References

[DEPI incident analysis of TanStack](https://depi.security/blog/20260511-tanstack-supply-chain-compromise/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

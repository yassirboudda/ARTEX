# node-ipc case study · publisher and maintainer changes

DEPI connected a suspicious package release with changes around a dormant maintainer identity. Evaluate unexpected publisher activity alongside the release timeline.

## Defensive review
- Compare release timing and publisher metadata with the recent project history.
- Identify approved artifacts and teams that consumed the suspect version.
- Verify publisher changes through an independent maintainer channel.
- Record confirmed facts, assumptions, and the next review time.

## Evidence to retain

A publisher activity timeline and a scoped list of potentially affected builds.

## References

[DEPI incident analysis of node-ipc](https://depi.security/blog/20260514-node-ipc-compromised/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

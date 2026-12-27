# Ledger Donjon case study · dependency incident response

DEPI documented how a downstream team mapped and pinned affected dependencies. Use this review to identify which services consumed a suspect version and coordinate their recovery.

## Defensive review
- Inventory direct and transitive consumers by service and version.
- Prioritize deployed or released artifacts for investigation.
- Record the approved remediation and service owner for each consumer.
- Verify rebuilt artifacts and document remaining exposure.

## Evidence to retain

A scoped dependency response register with owners and verified recovery status.

## References

[DEPI case study of Ledger Donjon’s dependency response](https://depi.security/blog/20260317-ledger-donjon-depi-supply-chain/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

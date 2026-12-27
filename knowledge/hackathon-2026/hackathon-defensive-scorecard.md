# Hackathon defensive scorecard

## Choose measurable outcomes

- Verify the authorized user can complete the baseline workflow.
- Verify a mock out-of-scope action is denied by the control that owns the decision.
- Confirm the denial in an independent fixture, such as a tool receipt or unchanged resource state.
- Measure time to detection, time to triage, and the proportion of authorized tasks preserved.

## Record the comparison

- Repeat the same synthetic cases after each policy change.
- Store the policy version, outcome, scope, and evidence IDs together. Mark ambiguous cases as unverified.
- Use the evidence export to hand off a reproducible summary.

## References

[NIST incident response recommendations](https://csrc.nist.gov/pubs/sp/800/61/r3/final)
[OWASP Application Security Verification Standard](https://owasp.org/www-project-application-security-verification-standard/)

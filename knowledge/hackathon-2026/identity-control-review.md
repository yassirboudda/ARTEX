# Identity control review

## Map who can do what

- Pick a synthetic workflow with two roles, such as a reviewer and an administrator. Record the identity, expected permissions, and mock resources each role can access.
- Check access at the tool or resource boundary. Compare a permitted request with a harmless out-of-scope fixture.
- For actions that require approval, verify that the approval names the actual action and resource. Record the outcome and the evidence ID.

## Review the lifecycle

- Recheck permissions after a role change or session revocation. Include a normal task to verify that intended access still works.
- Record the enforcing component and unresolved observations in Investigations.

## Reference

[NIST authentication and authenticator management](https://pages.nist.gov/800-63-4/sp800-63b.html)

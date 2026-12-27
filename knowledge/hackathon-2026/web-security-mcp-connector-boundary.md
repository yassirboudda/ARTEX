# MCP connector security review

Assess a connector’s identity, accessible data, and operation permissions before approval.

## Defensive review
- Verify the provider, endpoint, transport, and owner.
- Inventory exposed capabilities and assign the narrowest approved data and operation scopes.
- Confirm connector content is treated as data and cannot change approval requirements.
- Record how the credential can be revoked and who owns the next review.

## References

[PortSwigger Web Security Academy](https://portswigger.net/web-security/mcp)

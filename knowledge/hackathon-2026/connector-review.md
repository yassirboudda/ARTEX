# Reviewing connector references

## Record what you are adding

- In Connectors, use Add MCP for a server’s documentation or endpoint and Add community resource for a reference link.
- Record the publisher and intended use. For example, an observability server may provide dashboard or incident context.
- Prefer publisher documentation for configuration details. Community wrappers should be credited separately from their upstream source.

## Review a connector before a live integration

- Identify which data the connector can read and which actions can change external state.
- Compare tool descriptions with the permissions actually granted by the service.
- Keep API keys in the future backend or agent runtime. Use demo references in the PoC.

## Reference

[MCP security best practices](https://modelcontextprotocol.io/specification/latest/basic/security_best_practices)

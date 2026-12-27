# Private response caching review

Verify that shared caches respect the application’s privacy and identity boundaries.

## Defensive review
- Inventory authenticated responses and document whether each may be stored in a shared cache.
- Review cache-control directives and how edge configuration interprets them.
- Check that account-specific content is never reused across synthetic accounts.
- Retain response metadata and the edge policy revision as evidence.

## References

[PortSwigger Web Security Academy](https://portswigger.net/web-security/web-cache-deception)

# Browser framing policy review

Verify which pages may be embedded and document the expected framing policy.

## Defensive review
- Identify pages that display sensitive data or allow consequential actions.
- Review the frame-ancestors policy on final application responses and verify approved embedding origins.
- Check that reverse proxies and error handlers preserve the intended policy.
- Retain representative response headers and a list of approved exceptions.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/clickjacking)

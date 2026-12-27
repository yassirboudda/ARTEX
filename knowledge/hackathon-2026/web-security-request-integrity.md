# Browser request integrity review

Verify that browser requests which change state carry the application’s required authorization and integrity checks.

## Defensive review
- Inventory browser-based actions that create, change, or delete state.
- Review the framework’s anti-CSRF checks and cookie policy for each relevant route.
- Check that unsafe actions require the intended HTTP method and reject requests missing required integrity metadata.
- Retain one expected success and one expected denial from the existing regression suite.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/cross-site-request-forgery-csrf)

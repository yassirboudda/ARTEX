# Output encoding and browser rendering review

Trace how untrusted data reaches browser rendering and verify the rendering controls.

## Defensive review
- Inventory the templates and client rendering functions that display user-supplied values.
- Verify output encoding matches the destination context and use safe DOM APIs for plain text.
- Review the approved sanitizer and allowlist for features that intentionally render HTML.
- Verify that harmless markup-like text displays literally in UI regression tests.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/cross-site-scripting-xss)

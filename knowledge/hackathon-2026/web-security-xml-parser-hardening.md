# XML parser configuration review

Check XML parser settings in application code and in dependencies that process XML documents.

## Defensive review
- List XML parser entry points, libraries, and the settings each production path uses.
- Verify external entity processing and external resource resolution are disabled where unnecessary.
- Review parser resource limits and confirm the worker uses a restricted identity.
- Record the configuration revision and evidence from parser regression tests.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/xml-external-entity-processing-xxe)

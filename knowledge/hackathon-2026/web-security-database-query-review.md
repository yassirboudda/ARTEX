# Database query parameterization review

Review application query construction and its database permissions.

## Defensive review
- Identify database queries that accept application input.
- Verify values are passed as bound parameters and dynamic identifiers use an approved allowlist.
- Review database permissions for the service identity and check that errors are handled safely.
- Retain the reviewed change and the result of the query regression tests.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/sql-injection)
[PortSwigger Web Security Academy](https://portswigger.net/web-security/sql-injection)

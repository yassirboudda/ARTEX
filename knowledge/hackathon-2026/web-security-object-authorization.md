# Object-level authorization review

Review the server-side policy for reading or changing application objects.

## Defensive review
- List the routes that read or change records and record the actor and owner for each route.
- Verify that server-side authorization applies to both individual and bulk operations.
- Run the application’s existing cross-tenant denial tests with synthetic accounts.
- Retain the policy decision, resource class, and test result without customer identifiers.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/idor)
[PortSwigger Web Security Academy](https://portswigger.net/web-security/api-testing)

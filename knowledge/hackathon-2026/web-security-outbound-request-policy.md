# Server-side outbound request policy review

Review how application services authorize outbound requests and isolate internal destinations.

## Defensive review
- Inventory features that fetch URLs or follow redirects on a user’s behalf.
- Check that destination policy is enforced on every network hop and covered by egress restrictions.
- Confirm the fetching service has no unnecessary credentials or network access.
- Retain policy decisions and synthetic allow-and-deny test results.

## References

[Intigriti Hackademy](https://www.intigriti.com/researchers/hackademy/server-side-request-forgery-ssrf)

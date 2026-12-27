# dbt case study · issue and comment automation

DEPI reported that user-controlled text reached a scripting context. Review how issue and comment data move through your workflows.

## Defensive review
- Inventory workflows that consume issue, pull request, or comment text.
- Confirm incoming text is handled as data and stays outside executable script templates.
- Check token permissions and runner network policy for each workflow.
- Verify quotes and punctuation remain literal in a harmless test fixture.

## Evidence to retain

A workflow inventory and evidence that untrusted text stays inert.

## References

[DEPI research on dbt issue-comment automation](https://depi.security/blog/20260701-find-comment-get-shell/)
[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)

# npm case study · command and dependency resolution

DEPI reported that command invocation can result in unexpected package resolution. Confirm the executable a CI step runs comes from an approved dependency.

## Defensive review
- Map each package-provided executable to its declared dependency.
- Verify the locked version and configured registry for the build.
- Confirm a missing executable causes the job to fail closed.
- Record the owner for discrepancies between commands and dependencies.

## Evidence to retain

A reviewed command inventory linked to the lockfile and registry policy.

## References

[DEPI research on npm command resolution](https://depi.security/blog/20260521-npx-used-confusion-and-its-super-effective/)
[npm CLI command resolution](https://docs.npmjs.com/cli/v11/commands/npx/)

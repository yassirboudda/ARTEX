# Windows protection review

## Compare intended and observed controls

- Record the fixture OS build, application, and intended protection policy.
- Check whether the policy applies to the expected executable and whether the relevant sensor was active in the observation window.
- Review audit and enforcement events separately. Preserve the observed action and evidence ID.

## Prepare a review decision

- Run a benign application workflow before and after the simulated policy change.
- Flag unexpected compatibility issues for the application owner. Review any exception against its stated scope and expiry.

## References

[Microsoft Exploit Protection](https://learn.microsoft.com/en-us/windows/security/operating-system-security/virus-and-threat-protection/exploit-protection)
[Microsoft attack surface reduction events](https://learn.microsoft.com/en-us/defender-endpoint/attack-surface-reduction-windows-events)

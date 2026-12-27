# Windows crash triage

## Capture the observation

- Record the fixture host, OS build, crash time, and affected component. Preserve the original dump and note where it came from.
- Use the debugger summary to record the exception code, affected module, and available stack context. Mark missing symbols or incomplete dumps in the record.
- Compare multiple reports by build and timestamp before treating them as one incident.

## Report the result

- Record the observed failure separately from any suspected cause. A crash alone does not establish exploitability.
- Attach the evidence identifiers and assign a reviewer to compare the result with a known-good fixture.

## Reference

[Microsoft debugger analysis reference](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/using-the--analyze-extension)

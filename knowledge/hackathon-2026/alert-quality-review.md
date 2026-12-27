# Alert quality review

## Compare expected and observed evidence

- Choose a synthetic event that should raise an alert and a routine event that should stay quiet.
- Record the expected signal, its source, and the observation window before reviewing the result.
- Track missed detections and false positives separately. Keep sensor coverage gaps visible as unknowns.

## Record the result in Red Ami

- Use Defense review to inspect the event timeline, then send a completed finding to Investigations.
- Record the confidence, owner, and rationale. A confirmed alert and a confirmed containment outcome are distinct observations.
- Repeat the same cases after a control change so the outcome stays comparable.

## References

[MITRE D3FEND](https://d3fend.mitre.org/)
[OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

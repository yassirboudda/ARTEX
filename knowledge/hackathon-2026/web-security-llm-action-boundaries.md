# Web application LLM permission review

Review how external text and retrieved content interact with the app’s LLM tool permissions.

## Defensive review
- Map incoming text, retrieved records, and third-party content as untrusted inputs.
- Verify that the application checks tool permissions outside the model.
- Confirm consequential actions require the intended approval and scoped service identity.
- Record an expected denial using a benign synthetic instruction and verify the decision is logged.

## References

[PortSwigger Web Security Academy](https://portswigger.net/web-security/llm-attacks)

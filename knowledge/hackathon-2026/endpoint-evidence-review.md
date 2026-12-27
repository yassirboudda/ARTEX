# Endpoint alert evidence review

## Establish context

- Record the fixture host, user role, sensor state, and observation window.
- Put the process relationship, file observation, and network record on the same timeline where those sources are available.
- Distinguish an observed event from an inference. Record missing logs and whether the sensor was healthy during the window.

## Finish the decision

- Compare the event with the exercise’s expected behavior and assign an owner.
- Record whether defensive controls alerted, prevented the mock action, or lacked enough evidence for a decision.
- Export the investigation with the evidence IDs and the reason for the final disposition.

## References

[Microsoft Sysmon events](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon)
[Velociraptor documentation](https://docs.velociraptor.app/docs/)
[Volatility 3 documentation](https://volatility3.readthedocs.io/en/latest/)

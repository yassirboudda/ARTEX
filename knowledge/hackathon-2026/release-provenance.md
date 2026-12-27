# Release evidence and provenance

## Capture the release identity

- Record the approved revision, artifact digest, builder identity, and release destination for the synthetic package.
- Keep the build record and approval together so a reviewer can trace which artifact was reviewed.
- Use an independent record to check that the artifact being promoted matches the reviewed digest.

## Investigate a mismatch

- Hold the simulated release while the reviewer checks the recorded revision, builder, and digest.
- Preserve the original approval and build evidence. Record the reason for the final disposition in Investigations.

## References

[SLSA specification](https://slsa.dev/spec/v1.1/)
[NIST Secure Software Development Framework](https://csrc.nist.gov/pubs/sp/800/218/final)

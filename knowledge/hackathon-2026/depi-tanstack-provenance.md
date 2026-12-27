# TanStack case study · provenance verification

DEPI reported that affected artifacts had provenance records. Use attestations alongside artifact and source verification.

## Defensive review
- Match each published digest to the corresponding attestation subject.
- Verify the expected source revision, builder identity, and release job.
- Investigate any mismatch between approved source and build inputs.
- Record the publication decision and unresolved evidence gaps.

## Evidence to retain

An artifact-to-source record that supports release approval or quarantine.

## References

[DEPI incident analysis of TanStack](https://depi.security/blog/20260511-tanstack-supply-chain-compromise/)
[SLSA v1.2 provenance](https://slsa.dev/spec/v1.2/provenance)

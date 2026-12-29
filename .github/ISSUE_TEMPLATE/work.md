---
name: Development work
about: Report a defect or propose a technical task, investigation or decision
---

## Outcome

Name the type of work and who is affected. For an investigation, name the decision the evidence will inform.

For a bug, start the title with `[Bug]` and describe the failure.

- Impact, severity, frequency and any workaround
- Affected versions, last known working build and environment, where known
- Observed result and known steps with invented data. Label any proposed steps that still need verification
- Expected result and the requirement it follows
- What is confirmed, what is reported and what remains unknown

Omit private customer details, credentials and raw logs.

## Scope

Give the product, target repositories, parent Feature URL if applicable, affected areas, exclusions, prerequisites, work this blocks and shared resources.

## Acceptance cases

1. Give the smallest reproduction or the evidence still needed to confirm the report.
2. Describe the check that proves the outcome. For a bug, propose a regression test expected to fail before the fix and pass afterward. Explain how to verify the user path.
3. Identify what must remain usable and how to roll back any change.

## References

Cite the relevant decisions and the approved location for redacted evidence.

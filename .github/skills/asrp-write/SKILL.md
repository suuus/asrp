---
name: asrp-write
description: Draft or review an ASRP Structure record from confirmed architecture, ownership, policy, workflow, and evidence requirements.
---

# Write Structure

Identify confirmed actors, components, agents, responsibilities, interfaces,
dependencies, gates, entry points, artifacts, and evidence obligations. Preserve
unknowns outside the record rather than inventing them.

For routine development, prefer one confirmed `repository-development` entry
point and reuse confirmed repository checks. Add a separate entry point only
for a different workflow, boundary, or gate set. Leave routine scoped Intent
to preflight; record exact pins only for deliberate implementation dependencies.
Ensure active decisions' declared implementation policy, artifact, and evidence
references resolve through the selected gates, artifacts, and Evidence
requirements. Reuse an existing control when possible; add Structure only when
a required control is genuinely missing.

Author canonical `ape-structure-record/v1` JSON, run `asrp validate`, and keep
drafts inactive until the user confirms effective status.

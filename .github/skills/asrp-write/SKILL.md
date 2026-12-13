---
name: asrp-write
description: Draft or review an ASRP Structure record from confirmed architecture, ownership, policy, workflow, and evidence requirements.
---

# Write Structure

Identify confirmed actors, components, agents, responsibilities, interfaces,
dependencies, gates, entry points, artifacts, and evidence obligations. Preserve
unknowns outside the record rather than inventing them.

## Scaffold, do not reverse-engineer

Never read installed `asrp`, `isee`, `adrp`, or `aerp` package source to learn
record formats or ISEE gate rules. Scaffold with the CLI, then review:

```bash
asrp new \
  --structure-id STR-CUSTOMER-PLATFORM \
  --title "Customer platform repository development" \
  --scope "customer platform account operations" \
  --owner "Customer Platform team" \
  --gate unit-tests \
  --gate-command "python3 -m unittest discover -s tests" \
  --output .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json
asrp validate .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json
asrp verify .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json --artifact-root .
```

`asrp new` writes a draft `ape-structure-record/v1` with the owning team, a
`repository` component, a blocking control gate whose `isee_check` runs the
digest-pinned `./scripts/<gate>` wrapper, the `repository-development` entry
point (change with `--entry-point`; runner `copilot-cli` unless `--runner`),
and a `<gate>-assessment` Evidence requirement. It creates the gate script
when missing; `--gate-command` must be one command without pipes,
redirection, chaining, or substitution. Use `--gate-script` to pin an existing
executable instead. Confirm the owner and command with the user; never invent
them. The ADRP decision's `execution_contract` should map to the printed
`gate_id` and `evidence_requirement_id`.

Keep drafts outside `.github/structures` so they are never mistaken for
canonical Structure.

## Activation is a human step

Do not run `asrp activate` and do not hand-edit `status`. Ask the user to
review the draft and run:

```bash
asrp activate \
  --target .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json \
  --output .github/structures/STR-CUSTOMER-PLATFORM.v1.json
```

## Extending Structure

For routine development, prefer one confirmed `repository-development` entry
point and reuse confirmed repository checks. Add a separate entry point only
for a different workflow, boundary, or gate set. Leave routine scoped Intent
to preflight; record exact pins only for deliberate implementation dependencies.
Ensure active decisions' declared implementation policy, artifact, and evidence
references resolve through the selected gates, artifacts, and Evidence
requirements. Reuse an existing control when possible; add Structure only when
a required control is genuinely missing. After editing a draft, rerun
`asrp validate` and `asrp verify`, and keep it inactive until the user
activates it.

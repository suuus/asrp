# Recording Structure

## What belongs in ASRP

Use ASRP when Intent has been materialised into stable operating Structure:

- component and service boundaries;
- agent capabilities and tool boundaries;
- ownership and escalation;
- interfaces and dependencies;
- blocking and advisory gates;
- policy and control artifacts;
- execution workflows and entry points;
- Evidence obligations.

Do not use ASRP for aspirations, unapproved options, runtime results, or a copy
of every architecture document. ADRP owns decision-bearing Intent; AERP owns
observed Evidence.

## Workflow

1. Resolve active ADRP records.
2. Identify the Structure that implements them.
3. Scaffold a draft with `asrp new` (below) instead of hand-writing JSON or
   reading installed package source to learn the format.
4. Preserve existing architecture and policy artifacts; hash and reference them.
5. Record actors, elements, gates, and entry points.
6. Define Evidence obligations.
7. Pin exact ADRP records with `asrp bind-intent` only for deliberate
   implementation dependencies. For routine rules, use scoped ISEE preflight.
8. Validate and verify artifacts.
9. A human reviews the draft and makes it effective with `asrp activate`.
10. Compile the execution manifest through ISEE preflight for governed work.
11. Review Structure when Evidence or architecture drift invalidates it.

## Scaffolding a gated repository Structure

```bash
asrp new \
  --structure-id STR-CUSTOMER-PLATFORM \
  --title "Customer platform repository development" \
  --scope "customer platform account operations" \
  --owner "Customer Platform team" \
  --gate unit-tests \
  --gate-command "python3 -m unittest discover -s tests" \
  --output .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json
```

| Flag | Default | Meaning |
|---|---|---|
| `--structure-id` | required | `STR-` identifier |
| `--title` | required | Record title |
| `--scope` | required, repeatable | Scope the Structure applies to |
| `--owner` | required | Owning team; becomes the `team` actor |
| `--entry-point` | `repository-development` | Entry point that requires the gate |
| `--runner` | `copilot-cli` | Entry point runner |
| `--gate` | required | Blocking gate identifier |
| `--gate-command` | required when the script is missing | One shell-free command the gate runs |
| `--gate-script` | `scripts/<gate>` | Executable the gate runs, pinned by digest |
| `--artifact-root` | `.` | Repository root containing the gate script |
| `--output` | required | Draft path; never overwritten |

The draft contains the owner actor, a `repository` component that depends on a
`control-gate` element with `properties.isee_check = "./scripts/<gate>"`, the
blocking gate, the entry point requiring it, a `<gate>-assessment` Evidence
requirement (`assessment`, required result `passed`, artifact role `report`),
and the gate script as a digest-pinned `control` artifact. A generated gate
script runs the command without a shell from the repository root, prints
`{"passed": true|false, ...}` JSON, and exits non-zero on failure: the
contract `isee run` executes and captures as AERP Evidence.

Keep drafts outside `.github/structures`. After review, a human runs:

```bash
asrp activate \
  --target .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json \
  --output .github/structures/STR-CUSTOMER-PLATFORM.v1.json
```

`asrp activate` writes a new effective copy with `lifecycle.effective_from`
set to now (UTC) and `integrity.record_fingerprint` computed, refuses to
overwrite, validates, and prints the path and fingerprint. Agents must not run
it or hand-edit `status`.

## Safety questions

- Is every owner confirmed?
- Does every entry point identify its required gates?
- Are blocking and advisory semantics explicit?
- Are artifact paths portable and hashes current?
- Are dependencies complete?
- Is every Evidence obligation measurable?
- Are ADRP bindings exact?
- Would a new operator understand where execution begins and where it must stop?

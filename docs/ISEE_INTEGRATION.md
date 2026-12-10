# ASRP in ISEE

ISEE is the operating framework documented at
[agentile.org](https://agentile.org).

## Install

```bash
copilot plugin marketplace add suuus/isee-plugins
copilot plugin install isee-suite@isee
```

This loads the complete ADRP → ASRP → Execution → AERP workflow. Install only
ASRP with `copilot plugin install asrp@isee`.

## Regular Copilot

Use the confirmed `repository-development` entry point for ordinary work
and reuse its existing checks. ISEE preflight compiles active Structure and
scoped ADRP Intent together:

```bash
isee preflight --scope "this repository" --action "Implement the requested change" --summary
```

ISEE writes the manifest to `.github/isee/execution-manifest.json` and
generates `.github/instructions/isee.instructions.md`, which Copilot loads
automatically. For one session, explicitly attach the manifest:

```text
@.github/isee/execution-manifest.json implement the requested change
```

The ratified ADRP execution contract references reusable ASRP gate and Evidence
requirement IDs. ASRP owns their definitions; ISEE checks that the selected
entry point requires the mapped gates and that the Evidence and exact results
match. Keep explicit Structure pins only for deliberate exact-version
dependencies. Reuse controls for new Intent unless a control actually needs
to change.

## Local and commit-time gates

Declare local checks using the [ISEE local-check contract](https://github.com/suuus/isee/blob/main/docs/AGENTIC_FLOW.md#local-checks).
The ISEE 0.4.0 source CLI can also run these checks on the staged snapshot with
its [opt-in Git hook](https://github.com/suuus/isee/blob/main/docs/REGULAR_COPILOT.md#opt-in-to-the-hook).
Use fast, side-effect-free checks that do not need working-tree Git metadata
or unstaged files. The hook reuses an authorized preflight; ASRP defines
controls but does not approve execution. Keep required CI for merge enforcement.

## Agentic flow

```text
ADRP resolve and autonomy
    ↓
ASRP resolve and compile
    ↓
human or policy approval
    ↓
execution agent or platform
    ↓
AERP capture and verify
    ↓
ADRP/ASRP review on material drift
```

The execution system receives the manifest rather than every rich source
document. Evidence should bind to both ADRP and ASRP fingerprints.

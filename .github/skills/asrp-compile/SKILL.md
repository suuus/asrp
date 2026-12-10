---
name: asrp-compile
description: Compile active ASRP Structure into a deterministic ISEE execution manifest for a named entry point.
---

# Compile an execution manifest

In the ISEE workflow, use `isee preflight` instead of compiling manually. It
passes ADRP's scope- and time-matched resolution via `--intent-resolution`,
binds all active Intent for that scope, and evaluates the exact action's
autonomy. ISEE also checks the active decisions' declared implementation
references against selected gates, artifacts, and Evidence requirements. If
coverage is incomplete, stop and route the missing reference to its owner;
manual compilation or approval must not bypass the gap. If an explicit
Structure pin is stale, route it to its owner.

For standalone compilation from explicit ASRP pins only:

```bash
asrp compile .github/structures \
  --scope "production deployments" \
  --entry-point production-deployment \
  --as-of "2026-10-02T12:00:00Z" \
  --output manifest.json
```

Show the user blocking gates, runner, command, Intent and Structure
fingerprints, and required Evidence before execution.

# ASRP — Ape Structure Record Profile

> The durable Structure record layer for the ISEE Framework.

**ASRP** binds ratified Intent to architecture, ownership, boundaries, policy,
controls, agents, workflows, execution entry points, and required Evidence.

Learn more about the ISEE operating framework at
[agentile.org](https://agentile.org).

```text
Intent → Structure → Execution → Evidence
 ADRP       ASRP                       AERP
```

ASRP is a binding profile, not a replacement for C4, ArchiMate, ISO/IEC/IEEE
42010, Backstage, OpenAPI, AsyncAPI, Terraform, Bicep, Kubernetes, OPA, Cedar,
DMN, OSCAL, or GitHub workflows. It fingerprints and connects those artifacts
so an execution system can consume a small, explicit contract.

## Install with GitHub Copilot

Install the complete [ISEE plugin suite](https://github.com/suuus/isee-plugins):

```bash
copilot plugin marketplace add suuus/isee-plugins
copilot plugin install isee-suite@isee
```

To load only the ASRP agent and skills:

```bash
copilot plugin install asrp@isee
```

Use the suite's `isee-setup` skill to install or diagnose the deterministic
CLIs explicitly.

## Install the CLI from a checkout

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
asrp --version
```

## Core commands

```bash
asrp capabilities
asrp validate structure.json
asrp fingerprint structure.json
asrp inspect structure.json
asrp bind-intent structure.json decision.json --output structure.bound.json
asrp verify structure.json --artifact-root .
asrp resolve .github/structures --scope "production deployments"
asrp graph .github/structures
asrp compile .github/structures \
  --scope "production deployments" \
  --entry-point production-deployment \
  --output .github/isee/execution-manifest.json
asrp new --structure-id STR-CUSTOMER-PLATFORM \
  --title "Customer platform repository development" \
  --scope "customer platform account operations" \
  --owner "Customer Platform team" \
  --gate unit-tests --gate-command "python3 -m unittest discover -s tests" \
  --output .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json
asrp activate --target .github/structure-drafts/STR-CUSTOMER-PLATFORM.draft.json \
  --output .github/structures/STR-CUSTOMER-PLATFORM.v1.json
```

`asrp new` scaffolds a draft Structure with a blocking, digest-pinned gate
script that `isee run` can execute, creating the script from a shell-free
`--gate-command` when missing. `asrp activate` is the human step that makes a
reviewed draft effective with a fingerprint. See
[Recording Structure](docs/RECORDING_STRUCTURE.md).

The execution manifest carries exact ADRP Intent and ASRP Structure
fingerprints, selected elements, gates, artifacts, and Evidence requirements.
It is the contract ordinary Copilot instructions and automated execution agents
consume.

For governed work, use `isee preflight`. It supplies a scoped ADRP resolution
to `asrp compile --intent-resolution`; the manifest includes all active
Intent in that resolution without changing Structure records. Explicit ASRP
pins must still match exactly. Standalone compilation without a resolution
keeps the existing explicit-pin behavior.

## Documentation

- [Opt-in consumer verification](docs/CONSUMER_VERIFICATION.md)
- [Standard](docs/STANDARD.md)
- [Recording Structure](docs/RECORDING_STRUCTURE.md)
- [Agent integration](docs/AGENT_INTEGRATION.md)
- [ISEE integration](docs/ISEE_INTEGRATION.md)
- [Worked example](docs/examples/production-deployment.v1.json)

## Status

ASRP `0.2.3` is alpha. Fingerprints provide local integrity but do not prove
architecture fitness, policy correctness, ownership consent, or permission to
execute.

## License

[MIT](LICENSE)

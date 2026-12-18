# Opt-in consumer-verification profile

`isee-consumer-verification/v1` is an additive artifact profile for consumers
that must demonstrate implementation of governed policy. It does not change the
Structure record or execution-manifest schemas. Ordinary Structure compilation
without this artifact keeps its existing behavior.

This capability is available in ASRP 0.2.3. Check `asrp capabilities` instead of
assuming a plugin installation or an older CLI implements it. The optional
ISEE 0.4.17 reference adapter must also advertise the profile.
An unsupported host must not silently treat a required contract as enforced.

Humans own policy applicability, risk, verification adequacy and accountability.
Their systems own enforcement, observation and incident response. ASRP records
the declared obligations and validates their references; AERP links the evidence.
Neither establishes that a team's chosen controls are sufficient. An adopting
system may use its existing gate runners and evidence producers: deployment of
the ISEE Python/SQLite controller is not required by this contract.

## Declare and bind the contract

Start with [the example contract](examples/consumer-verification.v1.json).
Register it in the Structure's `artifacts` with:

```json
{
  "name": "consumer contract",
  "path": "consumer-contract.json",
  "digest": "sha256:<digest-of-the-file-bytes>",
  "role": "policy",
  "media_type": "application/vnd.isee.consumer-verification+json"
}
```

This is a fragment, not a complete Structure record. Replace the digest with
the actual file digest. Also register and pin every activation policy, optional
withdrawal policy and probe artifact referenced by the contract. The selected
blocking gate must reference the contract through one of its elements. Its
Evidence requirement must include a `report` artifact.

The contract names existing Structure actors and selected consumer elements.
It supplies explicit executor and target sets and an `effect_action` for separate
ADRP authorization. Managing verification does not authorize that effect.
Consumers need unique workload identities; observers cannot be the owner,
workload or executor. These are declared-role checks, not proof of authenticated
human identity or institutional independence. No reader, adjudicator, custodian
or escalation role is required by this profile.

Every consumer needs positive and negative activation probes plus withdrawal
probes. At least one activation probe must declare a `prior_result` different
from `expected_result`, so a matching configuration receipt is not the only
version check. ASRP validates the declarations and pinned bytes; it does not
execute the cases or prove their adequacy. Use native target observations in
ISEE to assess actual behavior.

`withdrawal_artifact_ref: null` means the native reference should have no active
policy. A pinned withdrawal artifact may instead restore a baseline rule.
The correct safe state is a domain decision, not a universal shutdown rule.

## Validate and compile

```bash
asrp capabilities
asrp compile .github/structures \
  --scope "synthetic consumer verification" \
  --entry-point repository-development \
  --artifact-root . \
  --output .github/isee/execution-manifest.json
asrp validate-consumer-contract consumer-contract.json \
  --manifest .github/isee/execution-manifest.json \
  --structures .github/structures \
  --artifact-root .
```

Use the entry point and scope actually declared in your Structure. For governed
work, prefer `isee preflight`, which supplies scoped ADRP Intent to compilation.
Direct compilation alone does not grant authority.

Compilation validates every selected artifact with the profile media type before
writing the manifest. Explicit contract validation also checks the bound Structure
fingerprints, scope, selected elements/gate, actor references, Evidence coverage
and referenced artifact bytes under the artifact root. Missing, changed or
out-of-root artifacts fail rather than producing partial coverage. Plain
`asrp validate` still validates the Structure envelope, not arbitrary attached
artifact semantics.

The result carries the validated contract, its canonical fingerprint and the
pinned byte digests. The [JSON schema](../schemas/isee-consumer-verification-v1.schema.json)
describes the shape. The deterministic validator additionally enforces references,
independence constraints and complete probe coverage.

## Runtime semantics

Consumers become ready independently; a new epoch invalidates every old grant.
A mismatch requires a new load receipt and all fresh probes. Grants are
single-use and cannot be delegated. The timing block contains only observation
freshness, receipt/withdrawal deadlines, clock skew and maximum grant lifetime.

Current status exposes an owner, reasons and overdue flags for an existing
monitor or incident system. Alert delivery, challenge/ruling workflows and
retention management are not part of this profile. Use platform identity,
isolation and evidence-storage policies; keep sensitive content out of journal
metadata. The earlier broader, unreleased contract is rejected rather than
silently accepting its removed obligations. Use a fresh reference run.

The executable two-consumer reference, its limitations and AERP export are
documented in [ISEE](https://github.com/suuus/isee/blob/main/docs/CONSUMER_VERIFICATION.md).
No ADRP precedence/outcome changes or AERP envelope changes are needed.

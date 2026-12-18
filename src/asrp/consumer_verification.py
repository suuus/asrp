"""Opt-in consumer-verification contracts attached to existing Structure artifacts."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "isee-consumer-verification/v1"
MEDIA_TYPE = "application/vnd.isee.consumer-verification+json"
TIMERS = {"observation_max_age_seconds", "receipt_deadline_seconds", "withdrawal_deadline_seconds",
          "clock_skew_seconds", "lease_max_seconds"}


class ContractError(ValueError):
    pass


def require(condition: Any, message: str) -> None:
    if not condition:
        raise ContractError(message)


def keys(value: Any, expected: set[str], label: str) -> None:
    require(isinstance(value, dict) and set(value) == expected, f"{label}: unexpected or missing fields")


def text(value: Any, label: str) -> None:
    require(isinstance(value, str) and value.strip() == value and 0 < len(value) <= 200, f"invalid {label}")


def strings(value: Any, label: str) -> None:
    require(isinstance(value, list) and 0 < len(value) <= 100, f"{label} must be a nonempty bounded list")
    for item in value:
        text(item, label)
    require(len(value) == len(set(value)), f"duplicate {label}")


def fingerprint(value: dict) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def validate(value: dict) -> None:
    keys(value, {"schema_version", "contract_id", "scope", "gate_id", "owner_ref", "observer_refs",
                 "consumers", "probes", "timing"}, "consumer contract")
    require(value["schema_version"] == SCHEMA, "unsupported consumer-verification profile")
    require(isinstance(value["contract_id"], str) and re.fullmatch(r"CV-[A-Z0-9][A-Z0-9-]{1,60}", value["contract_id"]),
            "invalid contract_id")
    for field in ("scope", "gate_id", "owner_ref"):
        text(value[field], field)
    strings(value["observer_refs"], "observer_refs")
    require(value["owner_ref"] not in value["observer_refs"], "owner cannot observe its own deployment")
    keys(value["timing"], TIMERS, "timing")
    for field, number in value["timing"].items():
        require(type(number) is int and (0 if field == "clock_skew_seconds" else 1) <= number <= 604800,
                f"invalid timing.{field}")
    require(isinstance(value["probes"], list) and 0 < len(value["probes"]) <= 100, "probes must not be empty")
    probes = {}
    for item in value["probes"]:
        keys(item, {"probe_id", "phase", "kind", "artifact_ref", "expected_result", "prior_result"}, "probe")
        for field in ("probe_id", "artifact_ref", "expected_result"):
            text(item[field], field)
        if item["prior_result"] is not None:
            text(item["prior_result"], "prior_result")
            require(item["prior_result"] != item["expected_result"], "discriminating probe needs distinct prior and expected results")
        require(item["phase"] in {"activate", "withdraw"}, "unknown probe phase")
        require(item["kind"] in ({"positive", "negative"} if item["phase"] == "activate" else {"withdrawal"}),
                "probe kind does not match phase")
        require(item["probe_id"] not in probes, "duplicate probe ID")
        probes[item["probe_id"]] = item
    require(isinstance(value["consumers"], list) and 0 < len(value["consumers"]) <= 100, "consumers must not be empty")
    consumers, identities = set(), set()
    for item in value["consumers"]:
        keys(item, {"consumer_id", "element_ref", "identity_ref", "executor_refs", "effect_action", "activation_artifact_ref",
                    "withdrawal_artifact_ref", "targets", "probe_refs"}, "consumer")
        for field in ("consumer_id", "element_ref", "identity_ref", "effect_action", "activation_artifact_ref"):
            text(item[field], field)
        if item["withdrawal_artifact_ref"] is not None:
            text(item["withdrawal_artifact_ref"], "withdrawal_artifact_ref")
        for field in ("executor_refs", "targets", "probe_refs"):
            strings(item[field], field)
        require(item["consumer_id"] not in consumers and item["identity_ref"] not in identities,
                "consumer and workload identities must be unique")
        consumers.add(item["consumer_id"])
        identities.add(item["identity_ref"])
        require(not set(value["observer_refs"]) & {item["identity_ref"], *item["executor_refs"]}, "consumer/executor cannot be its own observer")
        require(set(item["probe_refs"]) <= probes.keys(), "unknown consumer probe")
        selected = [probes[key] for key in item["probe_refs"]]
        require({probe["kind"] for probe in selected} == {"positive", "negative", "withdrawal"},
                "each consumer needs positive, negative and withdrawal checks")
        require(any(probe["phase"] == "activate" and probe["prior_result"] is not None for probe in selected),
                "each consumer needs a version-discriminating case")


def validate_binding(value: dict, manifest: dict, records: list[dict], artifact_path: str) -> dict:
    from . import cli

    validate(value)
    cli.validate_manifest(manifest)
    expected = {(item["structure_id"], item["record_id"], item["record_version"], item["record_fingerprint"])
                for item in manifest["structure_bindings"]}
    selected = []
    for record in records:
        cli.validate_record(record)
        identity = (record["structure_id"], record["record_id"], record["record_version"], cli.fingerprint(record))
        if identity in expected:
            selected.append(record)
    require(len(selected) == len(expected), "missing or changed bound Structure")
    actors = {actor["actor_id"] for record in selected for actor in record["actors"]}
    required_actors = {value["owner_ref"]}
    required_actors.update(value["observer_refs"])
    for consumer in value["consumers"]:
        required_actors.add(consumer["identity_ref"])
        required_actors.update(consumer["executor_refs"])
    require(required_actors <= actors, "profile references unknown actors")
    require(cli.normalise_scope(value["scope"]) == cli.normalise_scope(manifest["scope"]), "profile scope differs from manifest")
    gate = next((gate for gate in manifest["gates"] if gate["gate_id"] == value["gate_id"]), None)
    require(gate and gate["mode"] == "blocking" and value["gate_id"] in manifest["entry_point"]["required_gates"],
            "profile must be selected by a blocking gate")
    require(any(value["gate_id"] in item["gate_refs"] and "report" in item["artifact_roles"] for item in manifest["evidence_requirements"]),
            "consumer gate needs report Evidence")
    elements = {item["element_id"]: item for item in manifest["elements"]}
    require(all(item["element_ref"] in elements for item in value["consumers"]), "consumer is outside selected manifest")
    require(any(artifact_path in elements[ref]["artifact_refs"] for ref in gate["element_refs"] if ref in elements),
            "blocking gate must reference the contract artifact")
    artifacts = {item["path"]: item for item in manifest["artifacts"]}
    require(artifact_path in artifacts and artifacts[artifact_path]["role"] == "policy"
            and artifacts[artifact_path]["media_type"] == MEDIA_TYPE, "contract must be a typed policy artifact")
    required = {probe["artifact_ref"] for probe in value["probes"]}
    for consumer in value["consumers"]:
        required.add(consumer["activation_artifact_ref"])
        if consumer["withdrawal_artifact_ref"]:
            required.add(consumer["withdrawal_artifact_ref"])
    require(required <= artifacts.keys(), "consumer contract references unpinned artifacts")
    return {path: artifacts[path]["digest"] for path in required | {artifact_path}}


def unique_object(pairs):
    value = {}
    for field, item in pairs:
        require(field not in value, "duplicate JSON field in consumer contract")
        value[field] = item
    return value


def validate_file(path, root, manifest, records) -> dict:
    from . import cli

    path, root = Path(path).resolve(), Path(root).resolve()
    require(path.is_relative_to(root), "contract is outside artifact root")
    raw = path.read_bytes()
    require(len(raw) <= 256000, "consumer contract is too large")
    try:
        value = json.loads(raw, object_pairs_hook=unique_object)
    except (ValueError, UnicodeError) as exc:
        raise ContractError("invalid consumer contract JSON") from exc
    artifacts = validate_binding(value, manifest, records, path.relative_to(root).as_posix())
    for relative, expected in artifacts.items():
        target = (root / relative).resolve()
        require(target.is_relative_to(root) and target.is_file(), f"artifact unavailable: {relative}")
        content = raw if target == path else target.read_bytes()
        require(cli.digest_bytes(content) == expected, f"artifact changed: {relative}")
    return {"valid": True, "schema_version": SCHEMA, "contract": value,
            "contract_fingerprint": fingerprint(value), "artifact_digests": artifacts}


def command(args) -> dict:
    from . import cli

    manifest = cli.read_json(Path(args.manifest))
    records = [record for _path, record in cli.discover(args.structures)]
    return validate_file(args.path, args.artifact_root, manifest, records)

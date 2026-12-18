import copy
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from asrp import cli
from asrp.consumer_verification import ContractError, fingerprint, validate, validate_binding

ROOT = Path(__file__).resolve().parents[1]


class ConsumerContractTest(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads((ROOT / "docs/examples/consumer-verification.v1.json").read_text())

    def test_examples_are_additive_and_complete(self):
        validate(self.contract)
        self.assertTrue(fingerprint(self.contract).startswith("sha256:"))

    def test_empty_coverage_missing_cases_and_unbounded_authority_are_rejected(self):
        cases = []
        for field in ("consumers", "probes", "observer_refs"):
            changed = copy.deepcopy(self.contract)
            changed[field] = []
            cases.append(changed)
        for field, value in (("owner_ref", "observer"), ("schema_version", "unknown")):
            cases.append({**copy.deepcopy(self.contract), field: value})
        missing_case = copy.deepcopy(self.contract)
        missing_case["consumers"][0]["probe_refs"].remove("large-export")
        cases.append(missing_case)
        non_discriminating = copy.deepcopy(self.contract)
        non_discriminating["probes"][1]["prior_result"] = "deny"
        cases.append(non_discriminating)
        deadline = copy.deepcopy(self.contract)
        deadline["timing"]["lease_max_seconds"] = 0
        cases.append(deadline)
        no_effect = copy.deepcopy(self.contract)
        del no_effect["consumers"][0]["effect_action"]
        cases.append(no_effect)
        cases.append({**copy.deepcopy(self.contract), "reader_ref": "old-profile-reader"})
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ContractError):
                validate(case)

    def test_binding_requires_declared_actors_selected_gate_and_pinned_artifacts(self):
        source = json.loads((ROOT / "docs/examples/production-deployment.v1.json").read_text())
        value = self.contract
        source["scope"] = [value["scope"]]
        ids = {value["owner_ref"]}
        ids.update(value["observer_refs"])
        for consumer in value["consumers"]:
            ids.add(consumer["identity_ref"])
            ids.update(consumer["executor_refs"])
        source["actors"] = [{"actor_id": item, "actor_type": "system", "name": item, "uri": None} for item in ids]
        refs = {"contract.json", "policy.json", *(probe["artifact_ref"] for probe in value["probes"])}
        source["artifacts"] = [{"name": path, "path": path, "digest": "sha256:" + "a" * 64, "role": "policy",
            "media_type": "application/vnd.isee.consumer-verification+json" if path == "contract.json" else "application/json"} for path in refs]
        source["elements"] = [{"element_id": name, "element_type": "control-gate" if name == "gate" else "component",
            "name": name, "description": name, "owner_refs": ["owner"], "artifact_refs": sorted(refs),
            "depends_on": [], "properties": {}} for name in ("gate", "python-export", "sqlite-export")]
        source["gates"] = [{"gate_id": value["gate_id"], "name": "consumer checks", "mode": "blocking", "element_refs": ["gate"], "policy_refs": []}]
        source["entry_points"] = [{"entry_point_id": "reference", "name": "reference", "runner": "reference", "command": None,
            "element_refs": ["gate", "python-export", "sqlite-export"], "required_gates": [value["gate_id"]]}]
        source["evidence_requirements"] = [{"requirement_id": "CV-REPORT", "evidence_type": "assessment", "subject": "consumer checks",
            "required_results": ["passed"], "artifact_roles": ["report"], "criteria_refs": [], "gate_refs": [value["gate_id"]]}]
        source["integrity"]["record_fingerprint"] = None
        with tempfile.TemporaryDirectory() as directory:
            path, output = Path(directory) / "structure.json", Path(directory) / "manifest.json"
            for artifact in source["artifacts"]:
                target = Path(directory) / artifact["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(value if artifact["path"] == "contract.json" else {"synthetic": True}))
                artifact["digest"] = cli.digest_file(target)
            path.write_text(json.dumps(source))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["compile", str(path), "--scope", value["scope"], "--entry-point", "reference",
                                           "--artifact-root", directory, "--output", str(output)]), 0)
            manifest = json.loads(output.read_text())
            target = Path(directory) / "contract.json"
            malformed = copy.deepcopy(value)
            malformed["consumers"][0]["probe_refs"].remove("large-export")
            target.write_text(json.dumps(malformed))
            next(item for item in source["artifacts"] if item["path"] == "contract.json")["digest"] = cli.digest_file(target)
            path.write_text(json.dumps(source))
            rejected = Path(directory) / "rejected.json"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(["compile", str(path), "--scope", value["scope"], "--entry-point", "reference",
                                           "--artifact-root", directory, "--output", str(rejected)]), 2)
            self.assertFalse(rejected.exists())
            target.write_text(json.dumps(value))
            next(item for item in source["artifacts"] if item["path"] == "contract.json")["digest"] = cli.digest_file(target)
        validate_binding(value, manifest, [source], "contract.json")
        for alter in (lambda item: item.update(owner_ref="unknown"), lambda item: item.update(scope="elsewhere")):
            changed = copy.deepcopy(value)
            alter(changed)
            with self.assertRaises(ContractError):
                validate_binding(changed, manifest, [source], "contract.json")
        for field in ("identity_ref", "element_ref"):
            changed = copy.deepcopy(value)
            changed["consumers"][0][field] = "unknown"
            with self.subTest(field=field), self.assertRaises(ContractError):
                validate_binding(changed, manifest, [source], "contract.json")
        for field in ("artifacts", "evidence_requirements"):
            changed = copy.deepcopy(manifest)
            changed[field] = []
            with self.subTest(field=field), self.assertRaises((ContractError, cli.StructureError)):
                validate_binding(value, changed, [source], "contract.json")


if __name__ == "__main__":
    unittest.main()

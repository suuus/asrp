import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from asrp import cli


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs/examples/production-deployment.v1.json"


class CliTest(unittest.TestCase):
    def invoke(self, args: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli.main(args)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_example_validates_and_inspects(self) -> None:
        code, stdout, stderr = self.invoke(["validate", str(EXAMPLE)])
        self.assertEqual(code, 0, stderr)
        self.assertTrue(json.loads(stdout)["valid"])
        code, stdout, stderr = self.invoke(["inspect", str(EXAMPLE)])
        self.assertEqual(code, 0, stderr)
        self.assertEqual(json.loads(stdout)["structure_id"], "STR-PRODUCTION-DEPLOYMENT")

    def test_record_commands_accept_target_option(self) -> None:
        positional = self.invoke(["fingerprint", str(EXAMPLE)])
        self.assertEqual(self.invoke(["fingerprint", "--target", str(EXAMPLE)]), positional)
        self.assertEqual(self.invoke(["validate", "--target", str(EXAMPLE)])[0], 0)
        with self.assertRaises(SystemExit):
            self.invoke(["inspect", str(EXAMPLE), "--target", str(EXAMPLE)])

    def test_compile_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.json"
            second = Path(directory) / "second.json"
            base = [
                "compile",
                str(EXAMPLE),
                "--scope",
                "production deployments",
                "--entry-point",
                "production-deployment",
                "--as-of",
                "2026-10-02T14:00:00Z",
            ]
            code, _, stderr = self.invoke([*base, "--output", str(first)])
            self.assertEqual(code, 0, stderr)
            code, _, stderr = self.invoke([*base, "--output", str(second)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            manifest = json.loads(first.read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], cli.MANIFEST_SCHEMA_VERSION)
            self.assertEqual(len(manifest["evidence_requirements"]), 1)

    def test_compile_includes_scoped_intent_without_rewriting_structure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output, resolution, source = (root / name for name in ("manifest.json", "intent.json", "structure.json"))
            structure = json.loads(EXAMPLE.read_text(encoding="utf-8"))
            pinned = {
                "decision_id": "ADR-PINNED", "record_id": str(uuid.uuid4()), "record_version": 1,
                "record_fingerprint": "sha256:" + "a" * 64,
            }
            structure["intent_bindings"] = [pinned]
            extra = {**pinned, "decision_id": "ADR-EXTRA", "record_id": str(uuid.uuid4())}
            moment = "2026-10-02T14:00:00Z"
            declared = {
                "schema_version": "adrp-resolution/v1", "requested_scopes": ["production deployments"],
                "as_of": moment, "active": [pinned, {**extra, "title": "Add a rule"}], "errors": [],
            }
            source.write_text(json.dumps(structure))
            resolution.write_text(json.dumps(declared))
            args = [
                "compile", str(source), "--scope", "production deployments", "--entry-point",
                "production-deployment", "--as-of", moment, "--intent-resolution", str(resolution),
                "--output", str(output),
            ]
            code, _, stderr = self.invoke(args)
            self.assertEqual(code, 0, stderr)
            manifest = json.loads(output.read_text())
            self.assertEqual(manifest["intent_bindings"], sorted([extra, pinned], key=lambda item: item["decision_id"]))
            self.assertEqual(json.loads(source.read_text()), structure)
            self.assertEqual(self.invoke(["validate", str(output)])[0], 0)

            output.unlink()
            updated = {**pinned, "record_version": 2, "record_id": str(uuid.uuid4())}
            for changes, error in [
                ({"active": [updated, extra]}, "exact ASRP Intent pins not active"),
                ({"requested_scopes": ["somewhere else"]}, "match the manifest scope"),
                ({"as_of": "2026-10-03T14:00:00Z"}, "match the manifest compilation time"),
            ]:
                with self.subTest(changes=changes):
                    resolution.write_text(json.dumps({**declared, **changes}))
                    code, _, stderr = self.invoke(args)
                    self.assertEqual(code, 2)
                    self.assertIn(error, stderr)
                    self.assertFalse(output.exists())
            structure["intent_bindings"] = []
            source.write_text(json.dumps(structure))
            resolution.write_text(json.dumps({**declared, "active": [updated, extra]}))
            index = args.index("--as-of")
            code, _, stderr = self.invoke(args[:index] + args[index + 2:])
            self.assertEqual(code, 0, stderr)
            self.assertIn(updated, json.loads(output.read_text())["intent_bindings"])

    def test_tamper_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            record = json.loads(EXAMPLE.read_text(encoding="utf-8"))
            record["integrity"]["record_fingerprint"] = cli.fingerprint(record)
            path = Path(directory) / "structure.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            code, _, stderr = self.invoke(["validate", str(path)])
            self.assertEqual(code, 0, stderr)
            record["description"] = "changed"
            path.write_text(json.dumps(record), encoding="utf-8")
            code, _, stderr = self.invoke(["validate", str(path)])
            self.assertEqual(code, 2)
            self.assertIn("fingerprint mismatch", stderr)

    def test_artifact_verification(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "architecture/model.json"
            artifact.parent.mkdir()
            artifact.write_text('{"components":[]}\n', encoding="utf-8")
            record = json.loads(EXAMPLE.read_text(encoding="utf-8"))
            record["artifacts"] = [
                {
                    "name": "Architecture",
                    "path": "architecture/model.json",
                    "media_type": "application/json",
                    "digest": cli.digest_file(artifact),
                    "role": "architecture",
                }
            ]
            record["elements"][0]["artifact_refs"] = ["architecture/model.json"]
            record["integrity"]["record_fingerprint"] = cli.fingerprint(record)
            path = root / "structure.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            code, stdout, stderr = self.invoke(
                ["verify", str(path), "--artifact-root", str(root)]
            )
            self.assertEqual(code, 0, stderr)
            self.assertTrue(json.loads(stdout)["valid"])
            artifact.write_text('{"components":["changed"]}\n', encoding="utf-8")
            code, _, stderr = self.invoke(
                ["verify", str(path), "--artifact-root", str(root)]
            )
            self.assertEqual(code, 2)
            self.assertIn("artifact verification failed", stderr)

    def scaffold(self, root: Path, command: str) -> tuple[int, str, str]:
        return self.invoke([
            "new", "--structure-id", "STR-CUSTOMER-PLATFORM", "--title", "Customer platform",
            "--scope", "customer platform account operations", "--owner", "Customer Platform team",
            "--gate", "unit-tests", "--gate-command", command,
            "--artifact-root", str(root), "--output", str(root / "draft.json"),
        ])

    def test_new_scaffolds_isee_runnable_gate(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, stdout, stderr = self.scaffold(root, f"{sys.executable} -c pass")
            self.assertEqual(code, 0, stderr)
            self.assertEqual(json.loads(stdout)["isee_check"], "./scripts/unit-tests")
            draft = root / "draft.json"
            record = json.loads(draft.read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "draft")
            self.assertEqual(record["actors"][0]["actor_id"], "customer-platform-team")
            code, _, stderr = self.invoke(["verify", str(draft), "--artifact-root", str(root)])
            self.assertEqual(code, 0, stderr)
            script = root / "scripts/unit-tests"
            process = subprocess.run([str(script)], cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertIs(json.loads(process.stdout)["passed"], True)

            record["status"] = "effective"
            effective = root / "effective.json"
            effective.write_text(json.dumps(record), encoding="utf-8")
            manifest_path = root / "manifest.json"
            code, _, stderr = self.invoke([
                "compile", str(effective), "--scope", "customer platform account operations",
                "--entry-point", "repository-development", "--output", str(manifest_path),
            ])
            self.assertEqual(code, 0, stderr)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            gates = [item for item in manifest["elements"] if item["element_type"] == "control-gate"]
            self.assertEqual(gates[0]["properties"], {"isee_check": "./scripts/unit-tests"})
            self.assertEqual([item["path"] for item in manifest["artifacts"]], ["scripts/unit-tests"])
            self.assertEqual(manifest["evidence_requirements"][0]["requirement_id"], "unit-tests-assessment")

            code, _, stderr = self.scaffold(root, "true")
            self.assertEqual(code, 2)
            self.assertIn("refusing to overwrite", stderr)

    def test_new_gate_script_reports_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, _, stderr = self.scaffold(root, f"{sys.executable} -c 'raise SystemExit(3)'")
            self.assertEqual(code, 0, stderr)
            process = subprocess.run(
                [str(root / "scripts/unit-tests")], cwd=root, capture_output=True, text=True, check=False
            )
            self.assertNotEqual(process.returncode, 0)
            report = json.loads(process.stdout)
            self.assertIs(report["passed"], False)
            self.assertEqual(report["exit_code"], 3)

    def test_new_rejects_shell_commands(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, _, stderr = self.scaffold(root, "make test && rm -rf build")
            self.assertEqual(code, 2)
            self.assertIn("shell-free", stderr)
            self.assertFalse((root / "scripts/unit-tests").exists())

    def test_activate_makes_draft_effective(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, _, stderr = self.scaffold(root, "true")
            self.assertEqual(code, 0, stderr)
            output = root / "structures/STR-CUSTOMER-PLATFORM.v1.json"
            code, stdout, stderr = self.invoke(["activate", "--target", str(root / "draft.json"), "--output", str(output)])
            self.assertEqual(code, 0, stderr)
            result = json.loads(stdout)
            record = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "effective")
            self.assertIsNotNone(record["lifecycle"]["effective_from"])
            self.assertEqual(result["fingerprint"], record["integrity"]["record_fingerprint"])
            self.assertEqual(result["fingerprint"], cli.fingerprint(record))
            code, _, stderr = self.invoke(["activate", "--target", str(root / "draft.json"), "--output", str(output)])
            self.assertEqual(code, 2)
            self.assertIn("refusing to overwrite", stderr)
            code, _, stderr = self.invoke(["activate", "--target", str(output), "--output", str(root / "again.json")])
            self.assertEqual(code, 2)
            self.assertIn("only draft", stderr)


if __name__ == "__main__":
    unittest.main()

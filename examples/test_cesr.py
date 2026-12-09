import base64
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cbor2
from jsonschema import Draft7Validator
from keri.core.coring import Matter, MtrDex


ROOT = Path(__file__).parent
BIN = Path(sys.executable).parent


class CesrDigestExamplesTest(unittest.TestCase):
    def test_json_schema_validator_without_example_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "validate-json.py"
            shutil.copyfile(ROOT / "validate-json.py", script)
            schema = root / "schema.json"
            instance = root / "instance.json"
            schema.write_text('{"type": "string"}', encoding="utf-8")
            for value, expected in (("valid", True), (42, False)):
                with self.subTest(value=value):
                    instance.write_text(json.dumps(value), encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, "-B", script, schema, instance],
                        cwd=root, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode == 0, expected, result.stderr)

    def test_said_urn_prefix_and_text(self):
        cesr = "IO3qr_Pxd0rSiIZzdwxtZAl-ORvDYtfW-zSYLd8O_RjL"
        cases = (
            (f"urn:said:{cesr}", True),
            (f"urn:cesr:said:{cesr}", False),
            (f'urn:said:"{cesr}"', False),
            (f"urn:said:{cesr[:-1]}", False),
        )
        schema = json.loads((ROOT.parent / "exports" / "said.schema.json").read_text())
        validator = Draft7Validator(schema)
        with tempfile.TemporaryDirectory() as tmp:
            schema_path = Path(tmp) / "urn.cddl"
            instance_path = Path(tmp) / "urn.json"
            schema_path.write_text(
                "urn-example = said-urn\n"
                + (ROOT.parent / "exports" / "said.cddl").read_text(),
                encoding="utf-8",
            )
            for value, expected in cases:
                with self.subTest(value=value):
                    instance_path.write_text(json.dumps(value), encoding="utf-8")
                    result = subprocess.run(
                        shlex.split(os.environ.get("CDDL", "cddl"))
                        + [schema_path, "validate", instance_path],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode == 0, expected, result.stderr)
                    self.assertEqual(validator.is_valid(value), expected)

    def test_blake3_cesr_primitives(self):
        schema = json.loads((ROOT.parent / "exports" / "said.schema.json").read_text())
        validator = Draft7Validator(schema)
        cases = (
            (
                "blake3-256",
                "aa95faeede7041e63c6056bdcf10e6fbf709a355e539259da51a067e5dd27802",
                "EKqV-u7ecEHmPGBWvc8Q5vv3CaNV5TklnaUaBn5d0ngC",
            ),
            (
                "blake3-512",
                "aa95faeede7041e63c6056bdcf10e6fbf709a355e539259da51a067e5dd27802"
                "9c1c5435f8a91123b6d9f39b60136eae5826ce7be5acfbae66fa5255d0619152",
                "0DCqlfru3nBB5jxgVr3PEOb79wmjVeU5JZ2lGgZ-XdJ4ApwcVDX4qREjttnzm2ATb"
                "q5YJs575az7rmb6UlXQYZFS",
            ),
        )
        with tempfile.TemporaryDirectory() as tmp:
            instance = Path(tmp) / "digest.json"
            for algorithm, digest_hex, expected in cases:
                with self.subTest(algorithm=algorithm):
                    digest = bytes.fromhex(digest_hex)
                    instance.write_text(json.dumps({
                        "hash-alg-id": algorithm,
                        "hash-value": base64.urlsafe_b64encode(digest).decode().rstrip("="),
                    }), encoding="utf-8")
                    converted = subprocess.run(
                        [
                            BIN / "json2cesr", instance, "--said-json",
                            "--schema", ROOT.parent / "exports" / "said.cddl",
                            "--rule", "said-cesr",
                        ],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(converted.returncode, 0, converted.stderr)
                    self.assertEqual(converted.stdout, expected)
                    self.assertTrue(validator.is_valid(expected))
                    inspected = subprocess.run(
                        [BIN / "cesr2pretty"], input=expected, capture_output=True, text=True,
                    )
                    self.assertEqual(inspected.returncode, 0, inspected.stderr)
                    self.assertIn(f"raw={digest_hex}", inspected.stdout)

    def test_digest_object_requires_canonical_unpadded_base64url(self):
        schema = json.loads((ROOT.parent / "exports" / "said.schema.json").read_text())
        validator = Draft7Validator(schema)
        cases = {
            "AA": True,
            "AAA": True,
            "AAAA": True,
            "AAAAAA": True,
            "AAAAAAA": True,
            "_w": True,
            "__8": True,
            "____": True,
            "": False,
            "A": False,
            "AB": False,
            "AAB": False,
            "_x": False,
            "__9": False,
            "AA=": False,
            "AA+": False,
            "AA\n": False,
        }
        with tempfile.TemporaryDirectory() as tmp:
            instance_path = Path(tmp) / "instance.json"
            for value, expected in cases.items():
                with self.subTest(value=value):
                    instance = {"hash-alg-id": "sha-256", "hash-value": value}
                    instance_path.write_text(json.dumps(instance), encoding="utf-8")
                    result = subprocess.run(
                        shlex.split(os.environ.get("CDDL", "cddl"))
                        + [ROOT.parent / "exports" / "said.cddl", "validate", instance_path],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode == 0, expected, result.stderr)
                    self.assertEqual(validator.is_valid(instance), expected)

    def test_digest_examples(self):
        preimage = (ROOT / "common" / "preimage.data").read_bytes()
        examples = (
            (
                "said-cesr",
                "said-json-alg-digest",
                "sha-256",
                "said-urn-sha-256",
                MtrDex.SHA2_256,
                hashlib.sha256(preimage).hexdigest(),
                "edeaaff3f1774ad2888673770c6d64097e391bc362d7d6fb34982ddf0efd18cb",
                "IO3qr_Pxd0rSiIZzdwxtZAl-ORvDYtfW-zSYLd8O_RjL",
            ),
            (
                "said-blake2b-512",
                "said-json-blake2b-512-alg-digest",
                "blake2b-512",
                "said-urn-blake2b-512",
                MtrDex.Blake2b_512,
                hashlib.blake2b(preimage).hexdigest(),
                "426526ad3aa99ac6bbb98555c6c30b5a55189d0d7537d9214053b886f365a84b"
                "d7e68c91b544a8f485fa842c0ea9fbc4fb92277290264e685eed9e67b7621fc9",
                "0EBCZSatOqmaxru5hVXGwwtaVRidDXU32SFAU7iG82WoS9fmjJG1RKj0hfqELA6p-"
                "8T7kidykCZOaF7tnme3Yh_J",
            ),
        )
        for (name, json_name, algorithm, urn_name, code,
             actual_hash, digest_hex, expected_cesr) in examples:
            with self.subTest(name=name):
                self.assertEqual(actual_hash, digest_hex)
                digest = bytes.fromhex(digest_hex)
                wire = (ROOT / "cesr" / f"{name}.cesr").read_bytes()
                cesr = wire.removesuffix(b"\n").decode("ascii")
                self.assertEqual(cesr, expected_cesr)
                material = Matter(qb64=cesr)
                self.assertEqual(material.code, code)
                self.assertEqual(material.raw, digest)
                self.assertEqual(material.qb64, cesr)
                self.assertEqual(wire, material.qb64b + b"\n")
                self.assertEqual(
                    json.loads((ROOT / "cesr" / f"{name}-text.json").read_text()),
                    cesr,
                )
                self.assertEqual(
                    json.loads((ROOT / "json" / f"{json_name}.json").read_text()),
                    {
                        "hash-alg-id": algorithm,
                        "hash-value": base64.urlsafe_b64encode(digest).decode().rstrip("="),
                    },
                )
                self.assertEqual(
                    (ROOT / "urn" / f"{urn_name}.urn").read_text(),
                    f"urn:said:{cesr}\n",
                )
                self.assertEqual(
                    json.loads((ROOT / "urn" / f"{urn_name}.json").read_text()),
                    f"urn:said:{cesr}",
                )
                if code == MtrDex.SHA2_256:
                    cbor_path = ROOT / "cbor" / "said-cbor-alg-digest.cbor"
                    self.assertEqual(
                        cbor2.loads(cbor_path.read_bytes()),
                        [1, digest],
                    )
                    converted_cbor = subprocess.run(
                        [
                            BIN / "diag2cbor", ROOT / "cbor" / "said-cbor-alg-digest.diag",
                            "--schema", ROOT.parent / "exports" / "said.cddl",
                            "--rule", "said-alg-digest",
                        ],
                        capture_output=True,
                    )
                    self.assertEqual(converted_cbor.returncode, 0, converted_cbor.stderr)
                    self.assertEqual(converted_cbor.stdout, cbor_path.read_bytes())
                inspected = subprocess.run(
                    [BIN / "cesr2pretty", ROOT / "cesr" / f"{name}.cesr"],
                    capture_output=True, text=True,
                )
                self.assertEqual(inspected.returncode, 0, inspected.stderr)
                self.assertIn(f"raw={digest.hex()}", inspected.stdout)
                converted = subprocess.run(
                    [
                        BIN / "json2cesr", ROOT / "json" / f"{json_name}.json",
                        "--said-json", "--schema", ROOT.parent / "exports" / "said.cddl",
                        "--rule", "said-cesr",
                    ],
                    capture_output=True, text=True,
                )
                self.assertEqual(converted.returncode, 0, converted.stderr)
                self.assertEqual(converted.stdout, cesr)

    def test_said_json_requires_algorithm_digest_object(self):
        schema = json.loads((ROOT.parent / "exports" / "said.schema.json").read_text())
        json_rule_schema = {**schema, "allOf": [{"$ref": "#/definitions/said-json"}]}
        validator = Draft7Validator(json_rule_schema)
        root_validator = Draft7Validator(schema)
        examples = (
            (json.loads((ROOT / "json" / "said-json-alg-digest.json").read_text()), True),
            ("IO3qr_Pxd0rSiIZzdwxtZAl-ORvDYtfW-zSYLd8O_RjL", False),
        )
        with tempfile.TemporaryDirectory() as tmp:
            schema_path = Path(tmp) / "said-json.cddl"
            instance_path = Path(tmp) / "instance.json"
            schema_path.write_text(
                "example = said-json\n"
                + (ROOT.parent / "exports" / "said.cddl").read_text(),
                encoding="utf-8",
            )
            for value, expected in examples:
                with self.subTest(value=value):
                    instance_path.write_text(json.dumps(value), encoding="utf-8")
                    result = subprocess.run(
                        shlex.split(os.environ.get("CDDL", "cddl"))
                        + [schema_path, "validate", instance_path],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode == 0, expected, result.stderr)
                    self.assertEqual(validator.is_valid(value), expected)
                    self.assertTrue(root_validator.is_valid(value))

    def test_said_cbor_requires_algorithm_digest_tuple(self):
        examples = (
            (ROOT / "cbor" / "said-cbor-alg-digest.diag", True),
            ('"IO3qr_Pxd0rSiIZzdwxtZAl-ORvDYtfW-zSYLd8O_RjL"', False),
        )
        with tempfile.TemporaryDirectory() as tmp:
            diagnostic_path = Path(tmp) / "example.diag"
            for value, expected in examples:
                with self.subTest(value=value):
                    if isinstance(value, Path):
                        diagnostic_path.write_bytes(value.read_bytes())
                    else:
                        diagnostic_path.write_text(value, encoding="utf-8")
                    result = subprocess.run(
                        [
                            BIN / "diag2cbor", diagnostic_path,
                            "--schema", ROOT.parent / "exports" / "said.cddl",
                            "--rule", "said-cbor",
                        ],
                        capture_output=True,
                    )
                    self.assertEqual(result.returncode == 0, expected, result.stderr)
                    if not expected:
                        self.assertEqual(result.stdout, b"")

    def test_cbor_data_object_example(self):
        draft = (ROOT.parent / "draft-ssmith-said.md").read_text(encoding="utf-8")
        section = draft.split("### CDDL and CBOR Data Object Example\n", 1)[1]
        section, envelope = section.split("### COSE_Sign1 Envelope Structure\n", 1)
        diagnostics = re.findall(r"~~~ cbor-diag\n(.*?)\n~~~", section, re.DOTALL)
        self.assertEqual(len(diagnostics), 2)
        schema = re.search(r"~~~ cddl\n(.*?)\n~~~", section, re.DOTALL).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            schema_path = Path(tmp) / "example.cddl"
            diagnostic_path = Path(tmp) / "example.diag"
            example_path = Path(tmp) / "example.cbor"
            schema_path.write_text(
                schema + "\n" + (ROOT.parent / "exports" / "said.cddl").read_text(),
                encoding="utf-8",
            )
            encodings = []
            for diagnostic in diagnostics:
                diagnostic_path.write_text(diagnostic, encoding="utf-8")
                result = subprocess.run(
                    [
                        BIN / "diag2cbor", diagnostic_path, "--schema", schema_path,
                        "--rule", "said-example", "-o", example_path,
                    ],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                encodings.append(example_path.read_bytes())

        placeholder, final = [cbor2.loads(data) for data in encodings]
        self.assertEqual(placeholder["said"], [1, bytes(32)])
        self.assertEqual(final["said"], [1, hashlib.sha256(encodings[0]).digest()])
        self.assertEqual({**final, "said": placeholder["said"]}, placeholder)
        self.assertEqual(list(final), list(placeholder))
        self.assertEqual([cbor2.dumps(value) for value in (placeholder, final)], encodings)
        self.assertIn(final["said"][1].hex(), section)
        self.assertIn(hashlib.sha256(encodings[1]).hexdigest(), envelope)

    def test_cbor_generator_rejects_non_tuple_before_writing(self):
        diagnostic = '"IO3qr_Pxd0rSiIZzdwxtZAl-ORvDYtfW-zSYLd8O_RjL"'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cbor").mkdir()
            output = root / "cbor" / "example.cbor"
            output.write_bytes(b"existing output")
            result = subprocess.run(
                [
                    sys.executable, "-B", "-c",
                    "import generate, pathlib, sys; "
                    "generate.ROOT = pathlib.Path(sys.argv[1]); "
                    "generate.write_cbor('example', sys.argv[2])",
                    root, diagnostic,
                ],
                cwd=ROOT, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("CDDL validation failed", result.stderr)
            self.assertEqual(output.read_bytes(), b"existing output")

    def test_converter_rejects_mismatched_cddl_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "output.cesr"
            converted = subprocess.run(
                [
                    BIN / "json2cesr", ROOT / "json" / "said-json-alg-digest.json",
                    "--said-json", "--schema", ROOT.parent / "exports" / "said.cddl",
                    "--rule", "said-json-alg-digest", "--output", output,
                ],
                capture_output=True, text=True,
            )
            self.assertNotEqual(converted.returncode, 0)
            self.assertIn("CDDL validation failed", converted.stderr)
            self.assertFalse(output.exists())

    def test_bad_padding_passes_text_schema_but_inspector_rejects_it(self):
        preimage = (ROOT / "common" / "preimage.data").read_bytes()
        invalid = "I" + base64.urlsafe_b64encode(
            hashlib.sha256(preimage).digest()
        ).decode("ascii").rstrip("=")
        with tempfile.TemporaryDirectory() as tmp:
            instance = Path(tmp) / "invalid.json"
            instance.write_text(json.dumps(invalid), encoding="utf-8")
            schema = subprocess.run(
                shlex.split(os.environ.get("CDDL", "cddl"))
                + [ROOT.parent / "exports" / "said.cddl", "validate", instance],
                capture_output=True, text=True,
            )
            self.assertEqual(schema.returncode, 0, schema.stderr)
            inspected = subprocess.run(
                [BIN / "cesr2pretty"], input=invalid, capture_output=True, text=True,
            )
            self.assertNotEqual(inspected.returncode, 0)
            self.assertIn("pad", inspected.stderr.lower())


if __name__ == "__main__":
    unittest.main()

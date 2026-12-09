import copy
import json
import os
import random
import struct
import sys
from decimal import Decimal
import shutil
import tempfile
import unittest
from pathlib import Path

from conformance import SCOPE, artifact_rules, record_rules
from conformance.canonical import StrictJsonError, canonicalize, loads_strict
from conformance.runner import build_report, report_bytes
from conformance.schema_check import MANIFEST_SCHEMA, RECORD_SCHEMA, failing_errors, load_validator

ROOT = Path(__file__).resolve().parent.parent.parent


class CanonicalTests(unittest.TestCase):
    def test_orders_keys_and_escapes(self):
        self.assertEqual(canonicalize({"b": 1, "a": [True, None, "x\né"]}), '{"a":[true,null,"x\\né"],"b":1}'.encode())

    def test_rejects_floats_and_unsafe_integers(self):
        with self.assertRaises(ValueError):
            canonicalize({"a": 1.5})
        with self.assertRaises(ValueError):
            canonicalize({"a": 2 ** 53})

    def test_strict_loader(self):
        for bad in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b'\xef\xbb\xbf{}', b'\xff', b'{'):
            with self.assertRaises(StrictJsonError, msg=bad):
                loads_strict(bad)
        self.assertEqual(loads_strict(b'{"a":1}'), {"a": 1})


class ConversionTests(unittest.TestCase):
    def test_exact_values(self):
        self.assertEqual(record_rules.ms_to_ns(0.0), "0")
        self.assertEqual(record_rules.ms_to_ns(-0.0), "0")
        self.assertEqual(record_rules.ms_to_ns(1.5), "1500000")
        self.assertEqual(record_rules.ms_to_ns(0.1), "100000")
        self.assertEqual(record_rules.ms_to_ns(18446744073709.55), "18446744073709550000")

    def test_rejections(self):
        for value in (1e-7, -1.0, 18446744073709.56, float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError, msg=repr(value)):
                record_rules.ms_to_ns(value)
        with self.assertRaises(ValueError):
            record_rules.ms_to_ns(1)  # an int is not a binary64 value


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.records = load_validator(ROOT, RECORD_SCHEMA)
        self.manifests = load_validator(ROOT, MANIFEST_SCHEMA)
        self.record = json.loads((ROOT / "examples/valid/02-community-uint64-seed-and-time.json").read_text())

    def test_required_type_version_and_evidence_failures(self):
        cases = {
            "/#required": lambda r: r.pop("timebase"),
            "/inputs/0/at#type": lambda r: r["inputs"][0].__setitem__("at", 5),
            "/record_version#pattern": lambda r: r.__setitem__("record_version", "2.0.0"),
            "/evidence#const": lambda r: r.__setitem__("evidence", "PHYSICAL"),
            "/#additionalProperties": lambda r: r.__setitem__("extra", 1),
        }
        for identity, mutate in cases.items():
            record = copy.deepcopy(self.record)
            mutate(record)
            self.assertEqual(failing_errors(self.records, record), [identity], identity)

    def test_evidence_label_is_required(self):
        record = copy.deepcopy(self.record)
        del record["evidence"]
        self.assertEqual(failing_errors(self.records, record), ["/#required"])
        record["labels"] = ["SIMULATION_ONLY"]
        self.assertEqual(failing_errors(self.records, record), ["/#required"])

    def test_uint64_bounds(self):
        for text, ok in (("0", True), ("18446744073709551615", True), ("18446744073709551616", False),
                         ("007", False), ("-1", False), ("1.5", False), ("", False)):
            record = copy.deepcopy(self.record)
            record["inputs"][0]["at"] = text
            self.assertEqual(not failing_errors(self.records, record), ok, text)


class ConversionEquivalenceTests(unittest.TestCase):
    """The conversion uses Python repr digits. The record contract names the shortest round-trip digit string
    (RFC 8785 number serialization). These tests check the properties that make the two the same digits."""

    def test_python_uses_shortest_repr(self):
        self.assertEqual(sys.float_repr_style, "short")

    def test_repr_digits_round_trip_and_are_shortest(self):
        rng = random.Random(20261209)
        checked = 0
        while checked < 3000:
            value = struct.unpack(">d", rng.getrandbits(64).to_bytes(8, "big"))[0]
            if value != value or value in (float("inf"), float("-inf")) or value <= 0:
                continue
            checked += 1
            digits = Decimal(repr(value)).as_tuple().digits
            significant = len("".join(map(str, digits)).strip("0")) or 1
            self.assertEqual(float(repr(value)), value)
            if significant > 1:
                shorter = format(value, ".%de" % (significant - 2))
                self.assertNotEqual(float(shorter), value, repr(value))

    def test_conversion_is_exact_decimal_scaling(self):
        for text in ("0.001", "2.5", "123456.789", "1e10", "4503599627370.5"):
            value = float(text)
            expected = int(Decimal(repr(value)) * 1000000)
            self.assertEqual(record_rules.ms_to_ns(value), str(expected))


class StageTests(unittest.TestCase):
    def test_later_stages_never_run_after_a_failure(self):
        from conformance.runner import run_record
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        record = json.loads((ROOT / "examples/valid/01-motion-journal-minimal.json").read_text())
        record["inputs"][1]["sequence"] = 3          # a rules-stage failure
        record["evidence"] = "PHYSICAL"              # and a schema-stage failure
        path = Path(tmp) / "r.json"
        path.write_text(json.dumps(record))
        outcome = run_record(path, load_validator(ROOT, RECORD_SCHEMA))
        self.assertEqual(outcome, {"stage": "schema", "codes": ["/evidence#const"]})
        path.write_bytes(b'{"a":1,"a":2}')
        self.assertEqual(run_record(path, load_validator(ROOT, RECORD_SCHEMA)), {"stage": "parse", "codes": ["duplicate-key"]})


class IdentityTests(unittest.TestCase):
    def test_same_id_and_version_with_different_content_conflicts(self):
        manifest = json.loads((ROOT / "examples/artifact/valid/01-minimal-record-only/manifest.json").read_text())
        other = copy.deepcopy(manifest)
        other["producer"]["version"] = "9.9.9"
        self.assertEqual(artifact_rules.check_identity([("a", manifest), ("b", manifest)]), [])
        self.assertEqual(artifact_rules.check_identity([("a", manifest), ("b", other)]), ["A_IDENTITY_DIGEST_CONFLICT"])
        other["artifact_version"] = "1.0.1"
        self.assertEqual(artifact_rules.check_identity([("a", manifest), ("b", other)]), [])


class RecordRuleTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "examples/valid/01-motion-journal-minimal.json").read_text())

    def test_valid_record_has_no_rule_failures(self):
        self.assertEqual(record_rules.check_record(self.record), [])

    def test_each_rule(self):
        def seq(r): r["inputs"][1]["sequence"] = 3
        def time(r): r["inputs"][0]["at"] = "9999999999"
        def dup(r): r["outputs"].append(dict(r["outputs"][0], sequence=2))
        def stream(r): r["seeds"].append(dict(r["seeds"][0]))
        def cause(r): r["outputs"][0]["caused_by"] = ["nope"]
        expected = {"R_SEQUENCE_INPUTS": seq, "R_TIME_ORDER_INPUTS": time, "R_DUPLICATE_OUTPUT_ID": dup,
                    "R_DUPLICATE_STREAM_ID": stream, "R_CAUSED_BY_UNKNOWN": cause}
        for code, mutate in expected.items():
            record = copy.deepcopy(self.record)
            mutate(record)
            self.assertIn(code, record_rules.check_record(record), code)


class ArtifactRuleTests(unittest.TestCase):
    def setUp(self):
        self.records = load_validator(ROOT, RECORD_SCHEMA)
        self.manifests = load_validator(ROOT, MANIFEST_SCHEMA)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree = Path(self.tmp) / "tree"
        shutil.copytree(ROOT / "examples/artifact/valid/02-record-with-supporting-file", self.tree)

    def check(self):
        return artifact_rules.check_artifact(str(self.tree), self.manifests, self.records)

    def test_valid_tree_and_digest(self):
        codes, info = self.check()
        self.assertEqual(codes, [])
        self.assertRegex(info["artifact_digest"], r"^[0-9a-f]{64}$")

    def test_digest_ignores_key_order_but_not_content(self):
        manifest = json.loads((self.tree / "manifest.json").read_text())
        reordered = dict(reversed(list(manifest.items())))
        self.assertEqual(artifact_rules.artifact_digest(manifest), artifact_rules.artifact_digest(reordered))
        manifest["artifact_version"] = "1.0.1"
        self.assertNotEqual(artifact_rules.artifact_digest(manifest), artifact_rules.artifact_digest(reordered))

    def test_symlink_and_empty_directory(self):
        (self.tree / "empty").mkdir()
        self.assertEqual(self.check()[0], [])
        os.symlink("manifest.json", self.tree / "records" / "link.json")
        self.assertEqual(self.check()[0], ["A_NON_REGULAR_ENTRY"])

    def test_unlisted_and_missing(self):
        (self.tree / "extra.txt").write_text("x")
        self.assertEqual(self.check()[0], ["A_UNLISTED_FILE"])
        (self.tree / "extra.txt").unlink()
        (self.tree / "records/scripts/s1-basic.json").unlink()
        self.assertEqual(self.check()[0], ["A_MISSING_FILE"])

    def test_read_regular_refuses_links_and_non_regular(self):
        root = str(self.tree)
        self.assertEqual(artifact_rules.read_regular(root, "manifest.json")[:1], b"{")
        os.symlink("records", self.tree / "alias")
        os.symlink("manifest.json", self.tree / "final-link.json")
        (self.tree / "dir-entry").mkdir()
        for rel in ("alias/scenario-001.json", "final-link.json", "dir-entry", "records/../manifest.json",
                    "/etc/passwd", "records//scenario-001.json", "./manifest.json"):
            with self.assertRaises(artifact_rules.UnsafePath, msg=rel):
                artifact_rules.read_regular(root, rel)
        with self.assertRaises(FileNotFoundError):
            artifact_rules.read_regular(root, "records/absent.json")
        if hasattr(os, "mkfifo"):
            os.mkfifo(self.tree / "pipe")
            with self.assertRaises(artifact_rules.UnsafePath):
                artifact_rules.read_regular(root, "pipe")

    def test_listed_path_through_symlinked_directory_is_reported(self):
        manifest = json.loads((self.tree / "manifest.json").read_text())
        os.symlink("records", self.tree / "alias")
        manifest["files"].append(dict(manifest["files"][0], relative_path="alias/scripts/s1-basic.json"))
        (self.tree / "manifest.json").write_text(json.dumps(manifest))
        self.assertEqual(self.check()[0], ["A_NON_REGULAR_ENTRY"])

    def test_wrong_path_base_is_caught(self):
        manifest = json.loads((self.tree / "manifest.json").read_text())
        (self.tree / "scripts").mkdir()
        shutil.move(str(self.tree / "records/scripts/s1-basic.json"), str(self.tree / "scripts/s1-basic.json"))
        manifest["files"][0]["relative_path"] = "scripts/s1-basic.json"
        (self.tree / "manifest.json").write_text(json.dumps(manifest))
        self.assertEqual(self.check()[0], ["A_REFERENCE_NOT_IN_FILES"])


class ReportTests(unittest.TestCase):
    def test_report_passes_and_is_deterministic(self):
        first = report_bytes(build_report(ROOT))
        second = report_bytes(build_report(ROOT))
        self.assertEqual(first, second)
        report = json.loads(first)
        self.assertEqual(report["summary"]["failed"], 0)
        self.assertEqual(report["scope"], SCOPE)
        for phrase in ("simulator-backend correctness", "physical-hardware equivalence", "safety validation",
                       "producer authenticity", "acceptance of any task", "not proof of exhaustive correctness"):
            self.assertIn(phrase, report["scope"])
        self.assertRegex(report["environment"]["jsonschema"], r"^\d+\.\d+")
        self.assertEqual(report["evidence"], "SIMULATION_ONLY")
        self.assertEqual(sorted(report["contract_files"]), sorted(set(report["contract_files"])))
        self.assertRegex(report["fixture_set"]["id"], r"^[0-9a-f]{64}$")
        self.assertIn("contract_version_family", report)
        self.assertIn("version_family_check", report)
        self.assertNotIn("contract_versions", report)
        self.assertGreater(report["fixture_set"]["on_disk_count"], 0)

    def test_changed_expectation_is_reported_as_failure(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        copy_root = Path(tmp) / "repo"
        shutil.copytree(ROOT, copy_root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        expected = json.loads((copy_root / "conformance/expected.json").read_text())
        expected["examples/valid/01-motion-journal-minimal.json"] = {"stage": "schema", "codes": ["/#required"]}
        (copy_root / "conformance/expected.json").write_text(json.dumps(expected))
        report = build_report(copy_root)
        self.assertEqual(report["summary"]["failed"], 1)

    def test_every_invalid_fixture_has_a_stage_and_reason(self):
        expected = json.loads((ROOT / "conformance/expected.json").read_text())
        for fixture, outcome in expected.items():
            if "/invalid" in fixture:
                self.assertNotEqual(outcome["stage"], "pass", fixture)
                self.assertTrue(outcome["codes"], fixture)


if __name__ == "__main__":
    unittest.main()

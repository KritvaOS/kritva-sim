"""Artifact contract section 9: no field may present the artifact as physical, hardware-validated, certified or
safety evidence. The rule bans claims, not words (KCI-SIM-02)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from conformance import artifact_rules
from conformance.runner import build_report
from conformance.schema_check import MANIFEST_SCHEMA, RECORD_SCHEMA, load_validator

ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURE = "examples/artifact/invalid-rule/11-rule-physical-or-certified-claim"

CLAIMS = (
    "Hardware-validated and safety certified on a physical robot.",
    "Safety certified",
    "ISO 26262 certification passed",
    "Physically validated on the bench",
    "Not run on hardware; safety certified anyway",
    "Hardware tested, but not in a lab",
)
CAVEATS = (
    "Simulation only; not physical or safety validation.",
    "Seeds and time are scenario-declared; no hardware was involved.",
    "No physical or safety validation took place.",
    "Not safety certified.",
    "Never hardware-validated",
    "Without any certification",
    "This artifact isn't certified",
    "Timing is approximate",
)


class EvidenceClaimTests(unittest.TestCase):
    def setUp(self):
        self.manifests = load_validator(ROOT, MANIFEST_SCHEMA)
        self.records = load_validator(ROOT, RECORD_SCHEMA)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        self.tree = Path(tmp) / "tree"
        shutil.copytree(ROOT / "examples/artifact/valid/02-record-with-supporting-file", self.tree)
        self.manifest = json.loads((self.tree / "manifest.json").read_text())

    def codes_with(self, mutate):
        manifest = json.loads(json.dumps(self.manifest))
        mutate(manifest)
        (self.tree / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True))
        self.assertEqual([], [e for e in self.manifests.iter_errors(manifest)], "the manifest must stay schema-valid")
        return artifact_rules.check_artifact(str(self.tree), self.manifests, self.records)[0]

    def test_claim_in_limitations_is_rejected(self):
        for text in CLAIMS:
            self.assertEqual(self.codes_with(lambda m: m.__setitem__("limitations", [text])), ["A_EVIDENCE_CLAIM"],
                             text)

    def test_caveat_in_limitations_is_accepted(self):
        for text in CAVEATS:
            self.assertEqual(self.codes_with(lambda m: m.__setitem__("limitations", [text])), [], text)

    def test_claim_in_other_text_fields_is_rejected(self):
        mutations = {
            "producer.name": lambda m: m["producer"].__setitem__("name", "certified-sim"),
            "producer.version": lambda m: m["producer"].__setitem__("version", "1.0 safety-certified"),
            "files.role": lambda m: m["files"][0].__setitem__("role", "hardware_validated_script"),
            "artifact_id": lambda m: m.__setitem__("artifact_id", "run-safety-certified"),
        }
        for field, mutate in mutations.items():
            self.assertEqual(self.codes_with(mutate), ["A_EVIDENCE_CLAIM"], field)

    def test_negative_fixture_is_rejected_by_the_rules_stage(self):
        report = build_report(ROOT)
        row = {r["fixture"]: r for r in report["results"]}.get(FIXTURE)
        self.assertIsNotNone(row, "missing " + FIXTURE)
        self.assertEqual(row["actual"], {"stage": "rules", "codes": ["A_EVIDENCE_CLAIM"]})
        self.assertEqual(report["summary"]["failed"], 0)


if __name__ == "__main__":
    unittest.main()

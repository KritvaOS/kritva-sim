"""Parse-stage robustness: lone surrogates, numbers that overflow binary64, deep nesting and oversized
integers are rejected with a parse-stage code, and no input makes the checks raise (KCI-SIM-01).

The fuzz tests are deterministic: fixed seeds, the standard library only, no clock and no network."""
import json
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from conformance import artifact_rules, canonical, runner
from conformance.canonical import StrictJsonError, loads_strict
from conformance.schema_check import MANIFEST_SCHEMA, RECORD_SCHEMA, load_validator

ROOT = Path(__file__).resolve().parent.parent.parent
VALID_TREE = ROOT / "examples/artifact/valid/02-record-with-supporting-file"
MAX_DEPTH = getattr(canonical, "MAX_DEPTH", 64)
SEEDS = (0, 1, 2, 3, 4, 5, 6, 7)
ROUNDS = 40


def _code(raw):
    try:
        loads_strict(raw)
    except StrictJsonError as exc:
        return exc.code
    return None


class StrictLoaderTests(unittest.TestCase):
    def test_lone_surrogate_is_a_parse_code(self):
        for raw in (b'{"a":"\\ud800"}', b'{"a":"\\udfff"}', b'{"\\udc00":1}', b'["x\\ud83dy"]',
                    b'{"a":["\\ude00\\ud83d"]}'):
            self.assertEqual(_code(raw), "lone-surrogate", raw)

    def test_paired_surrogate_is_accepted(self):
        self.assertEqual(loads_strict(b'{"a":"\\ud83d\\ude00"}'), {"a": "\U0001F600"})

    def test_number_that_overflows_binary64_is_non_finite(self):
        for raw in (b'{"a":1e400}', b'{"a":-1e400}', b'[1.7976931348623159e308]'):
            self.assertEqual(_code(raw), "non-finite", raw)
        self.assertEqual(loads_strict(b'[1e308]'), [1e308])

    def test_nesting_is_bounded(self):
        at_limit = b"[" * MAX_DEPTH + b"]" * MAX_DEPTH
        self.assertEqual(_code(at_limit), None)
        for depth in (MAX_DEPTH + 1, 100000):
            self.assertEqual(_code(b"[" * depth + b"]" * depth), "invalid-json", depth)
            self.assertEqual(_code(b'{"a":' * depth + b"1" + b"}" * depth), "invalid-json", depth)
        # Brackets inside strings are not nesting.
        self.assertEqual(loads_strict(b'["' + b"[" * 1000 + b'"]'), ["[" * 1000])

    def test_oversized_integer_is_a_parse_code(self):
        self.assertEqual(_code(b'{"a":' + b"9" * 5000 + b"}"), "invalid-json")


class _Trees(unittest.TestCase):
    def setUp(self):
        self.manifests = load_validator(ROOT, MANIFEST_SCHEMA)
        self.records = load_validator(ROOT, RECORD_SCHEMA)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def tree(self, name):
        target = Path(self.tmp) / name
        shutil.copytree(VALID_TREE, target)
        return target


class NeverRaiseTests(_Trees):
    def test_lone_surrogate_in_manifest_is_reported_not_raised(self):
        tree = self.tree("surrogate")
        text = (tree / "manifest.json").read_text()
        (tree / "manifest.json").write_text(text.replace('"example-producer"', '"example-\\ud800-producer"'))
        self.assertEqual(artifact_rules.check_artifact(str(tree), self.manifests, self.records),
                         (["A_MANIFEST_UNREADABLE"], {}))
        outcome = runner.run_tree(tree, self.manifests, self.records)[0]
        self.assertEqual(outcome, {"stage": "parse", "codes": ["lone-surrogate"]})

    def test_integral_float_size_is_digested_not_raised(self):
        tree = self.tree("float-size")
        before = artifact_rules.check_artifact(str(tree), self.manifests, self.records)
        text = (tree / "manifest.json").read_text()
        self.assertIn('"size_bytes": 76', text)
        (tree / "manifest.json").write_text(text.replace('"size_bytes": 76', '"size_bytes": 76.0'))
        after = artifact_rules.check_artifact(str(tree), self.manifests, self.records)
        self.assertEqual(after, before)  # RFC 8785 writes 76.0 as 76, so the artifact digest is unchanged

    def test_generated_parse_cases_are_in_the_report(self):
        report = runner.build_report(ROOT)
        rows = {r["fixture"]: r for r in report["results"]}
        for name, code in (("generated/parse-lone-surrogate", "lone-surrogate"),
                           ("generated/parse-number-overflow", "non-finite"),
                           ("generated/parse-nesting-too-deep", "invalid-json")):
            self.assertTrue(name in rows, "missing " + name)
            self.assertEqual(rows[name]["actual"], {"stage": "parse", "codes": [code]}, name)
            self.assertTrue(rows[name]["pass"], name)
        self.assertEqual(report["summary"], {"passed": 86, "failed": 0})


_TOKENS = (b'"\\ud800"', b'"\\udfff"', b'1e400', b'-1e400', b'NaN', b'Infinity', b'9' * 4400, b'[' * 3000,
           b'{"a":' * 3000, b'\xff', b'\xef\xbb\xbf', b'"', b'\\', b'{', b'}', b'[', b']', b',', b':', b'null',
           b'18446744073709551616', b'1.5', b'-0', b'"\\u0000"', b'""')


def _mutate(rng, data):
    data = bytearray(data)
    for _ in range(rng.randint(1, 4)):
        choice = rng.randrange(5)
        pos = rng.randrange(len(data) + 1)
        if choice == 0 and data:
            data[min(pos, len(data) - 1)] = rng.randrange(256)
        elif choice == 1:
            data[pos:pos] = rng.choice(_TOKENS)
        elif choice == 2 and data:
            del data[pos:pos + rng.randint(1, 16)]
        elif choice == 3:
            data = data[:pos]
        else:
            data[pos:pos] = data[rng.randrange(len(data) + 1):][:rng.randint(1, 32)]
    return bytes(data)


def _value_mutations(rng, manifest):
    """Schema-shaped mutations: put awkward values into fields the schema leaves loose."""
    value = rng.choice(("\ud800", "a\udfffb", "x" * 300, 2 ** 53, 2 ** 64, -1, 1.5, 76.0, -0.0, 1e300, None, [],
                        {}, "\x00"))
    target = rng.randrange(4)
    if target == 0:
        manifest["producer"]["name"] = value
    elif target == 1:
        manifest.setdefault("limitations", []).append(value)
    elif target == 2:
        manifest["files"][0]["size_bytes"] = value
    else:
        manifest["records"][0]["record_id"] = value
    return json.dumps(manifest, ensure_ascii=True).encode("ascii")


class FuzzTests(_Trees):
    """No byte sequence makes loads_strict raise anything but StrictJsonError, and no tree makes
    check_artifact or the runner raise."""

    def test_loader_raises_only_strict_json_error(self):
        corpus = [p.read_bytes() for p in sorted((ROOT / "examples").rglob("*.json"))]
        for seed in SEEDS:
            rng = random.Random(seed)
            for _ in range(ROUNDS * 5):
                raw = _mutate(rng, rng.choice(corpus))
                try:
                    loads_strict(raw)
                except StrictJsonError as exc:
                    self.assertIn(exc.code, ("duplicate-key", "non-finite", "byte-order-mark", "not-utf8",
                                             "invalid-json", "lone-surrogate"))
                except Exception as exc:  # noqa: BLE001 - the point of the test
                    self.fail("seed %d: %s on %r" % (seed, type(exc).__name__, raw[:80]))

    def test_check_artifact_and_runner_never_raise(self):
        manifest_bytes = (VALID_TREE / "manifest.json").read_bytes()
        record_bytes = (VALID_TREE / "records/scenario-001.json").read_bytes()
        for seed in SEEDS:
            rng = random.Random(seed)
            for index in range(ROUNDS):
                tree = self.tree("s%d-%d" % (seed, index))
                kind = rng.randrange(3)
                if kind == 0:
                    (tree / "manifest.json").write_bytes(_mutate(rng, manifest_bytes))
                elif kind == 1:
                    (tree / "records/scenario-001.json").write_bytes(_mutate(rng, record_bytes))
                else:
                    (tree / "manifest.json").write_bytes(_value_mutations(rng, json.loads(manifest_bytes)))
                try:
                    codes, info = artifact_rules.check_artifact(str(tree), self.manifests, self.records)
                    outcome = runner.run_tree(tree, self.manifests, self.records)[0]
                    record_outcome = runner.run_record(tree / "records/scenario-001.json", self.records)
                except Exception as exc:  # noqa: BLE001 - the point of the test
                    self.fail("seed %d round %d: %s: %s" % (seed, index, type(exc).__name__, exc))
                self.assertEqual(codes, sorted(codes))
                self.assertTrue(all(isinstance(code, str) for code in codes))
                self.assertIsInstance(info, dict)
                self.assertIn(outcome["stage"], ("pass", "parse", "schema", "rules"))
                self.assertIn(record_outcome["stage"], ("pass", "parse", "schema", "rules"))
                shutil.rmtree(tree)


if __name__ == "__main__":
    unittest.main()

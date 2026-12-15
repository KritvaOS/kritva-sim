"""Runs every reference fixture, compares the outcome with conformance/expected.json and builds the report.

Stages, in order: parse (strict JSON), schema (JSON Schema 2020-12), rules (contract rules that a schema
cannot express). A fixture stops at the first stage it fails; later stages never run for it.
"""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

from . import REPORT_VERSION, SCOPE, artifact_rules, record_rules
from .canonical import StrictJsonError, load_strict
from .schema_check import (MANIFEST_SCHEMA, RECORD_SCHEMA, failing_errors, load_schema, load_validator,
                           validator_version)

CONTRACT_FILES = ("contract/SCENARIO_RECORD_CONTRACT.md", RECORD_SCHEMA,
                  "contract/ARTIFACT_INTERFACE_CONTRACT.md", MANIFEST_SCHEMA)
# The version family the suite was written for. The schemas must accept exactly this family.
VERSION_PATTERN = "^1\\.0\\.(0|[1-9][0-9]*)$"

# (source text of a binary64, expected nanoseconds or None for rejected), record contract section 4
CONVERSION_CASES = (
    ("0.0", "0"), ("-0.0", "0"), ("1.5", "1500000"), ("0.1", "100000"), ("1e-7", None), ("-1.0", None),
    ("18446744073709.55", "18446744073709550000"), ("18446744073709.56", None), ("nan", None), ("inf", None),
    ("-inf", None),
)

PASS = {"stage": "pass", "codes": []}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _files(root, rel):
    base = Path(root) / rel
    return sorted(base.glob("*.json")) if base.is_dir() else []


def _dirs(root, rel):
    base = Path(root) / rel
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def _loaded(path):
    try:
        return load_strict(path), None
    except StrictJsonError as exc:
        return None, {"stage": "parse", "codes": [exc.code]}
    except OSError:
        return None, {"stage": "parse", "codes": ["unreadable"]}


def run_record(path, record_validator):
    record, failure = _loaded(path)
    if failure:
        return failure
    errors = failing_errors(record_validator, record)
    if errors:
        return {"stage": "schema", "codes": errors}
    codes = record_rules.check_record(record)
    return {"stage": "rules", "codes": codes} if codes else dict(PASS)


def run_manifest_file(path, manifest_validator):
    manifest, failure = _loaded(path)
    if failure:
        return failure
    errors = failing_errors(manifest_validator, manifest)
    return {"stage": "schema", "codes": errors} if errors else dict(PASS)


def run_tree(path, manifest_validator, record_validator):
    """Parse and schema-check the manifest first; only then run the artifact rules."""
    manifest, failure = _loaded(os.path.join(path, "manifest.json"))
    if failure:
        return failure, {}, None
    errors = failing_errors(manifest_validator, manifest)
    if errors:
        return {"stage": "schema", "codes": errors}, {}, None
    codes, info = artifact_rules.check_artifact(str(path), manifest_validator, record_validator)
    return ({"stage": "rules", "codes": codes} if codes else dict(PASS)), info, manifest


def _generated_cases(workdir, root, record_validator, manifest_validator):
    """Cases git cannot store portably (links, FIFOs, case collisions) or that are deliberately malformed
    bytes. Yields (fixture id, outcome)."""
    source = Path(root) / "examples/artifact/valid/02-record-with-supporting-file"
    base_record = Path(root) / "examples/valid/02-community-uint64-seed-and-time.json"

    def fresh(name):
        target = Path(workdir) / name
        shutil.copytree(source, target)
        return target

    def tree(name, build=None):
        case = fresh(name)
        if build:
            build(case)
        return run_tree(case, manifest_validator, record_validator)[0]

    def symlink_file(case):
        os.symlink("manifest.json", case / "records" / "link.json")

    def symlink_dir(case):
        os.symlink("records", case / "linked-dir")

    def empty_dir(case):
        (case / "empty-directory").mkdir()

    def fifo(case):
        os.mkfifo(case / "records" / "pipe")

    def case_collision(case):
        manifest = json.loads((case / "manifest.json").read_text())
        manifest["files"].append(dict(manifest["files"][0], relative_path="records/Scripts/s1-basic.json"))
        (case / "records" / "Scripts").mkdir()
        shutil.copy(case / "records/scripts/s1-basic.json", case / "records/Scripts/s1-basic.json")
        (case / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    def duplicate_record_id(case):
        manifest = json.loads((case / "manifest.json").read_text())
        data = (case / "records/scenario-001.json").read_bytes()
        (case / "records/scenario-002.json").write_bytes(data)
        manifest["records"].append(dict(manifest["records"][0], relative_path="records/scenario-002.json"))
        (case / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    def listed_through_link(case):
        manifest = json.loads((case / "manifest.json").read_text())
        os.symlink("records", case / "alias")
        manifest["files"].append(dict(manifest["files"][0], relative_path="alias/scripts/s1-basic.json"))
        (case / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    yield "generated/listed-path-through-symlinked-directory", tree("listed-through-link", listed_through_link)
    yield "generated/symlink-in-tree", tree("symlink", symlink_file)
    yield "generated/symlinked-directory", tree("symlink-dir", symlink_dir)
    yield "generated/empty-directory-ignored", tree("empty-dir", empty_dir)
    yield "generated/case-colliding-paths", tree("case-collision", case_collision)
    yield "generated/duplicate-record-id", tree("duplicate-record-id", duplicate_record_id)
    if hasattr(os, "mkfifo"):
        yield "generated/fifo-in-tree", tree("fifo", fifo)

    raw = {"parse-duplicate-key": b'{"record_version":"1.0.0","record_version":"1.0.0"}',
           "parse-nan": b'{"record_version":NaN}',
           "parse-byte-order-mark": b"\xef\xbb\xbf" + base_record.read_bytes(),
           "parse-not-utf8": b"\xff\xfe\x00",
           "parse-lone-surrogate": b'{"record_version":"\\ud800"}',
           "parse-number-overflow": b'{"record_version":1e400}',
           "parse-nesting-too-deep": b'{"record_version":' + b"[" * 100000 + b"]" * 100000 + b"}"}
    for name, data in raw.items():
        path = Path(workdir) / (name + ".json")
        path.write_bytes(data)
        yield "generated/" + name, run_record(path, record_validator)


def build_report(root):
    root = Path(root)
    record_validator = load_validator(root, RECORD_SCHEMA)
    manifest_validator = load_validator(root, MANIFEST_SCHEMA)
    expected_all = json.loads((root / "conformance/expected.json").read_text())
    results, digests, fixture_lines, manifests = [], {}, [], []

    def record(fixture, actual):
        expected = expected_all.get(fixture)
        results.append({"fixture": fixture, "expected": expected, "actual": actual, "pass": expected == actual})

    patterns = (load_schema(root, RECORD_SCHEMA)["properties"]["record_version"]["pattern"],
                load_schema(root, MANIFEST_SCHEMA)["properties"]["manifest_version"]["pattern"])
    record("contract/version-patterns",
           dict(PASS) if patterns == (VERSION_PATTERN, VERSION_PATTERN) else {"stage": "rules", "codes": ["C_VERSION_FAMILY"]})

    for kind in ("valid", "invalid", "invalid-rule"):
        for path in _files(root, "examples/" + kind):
            fixture = path.relative_to(root).as_posix()
            fixture_lines.append("%s %s" % (fixture, sha256_file(path)))
            record(fixture, run_record(path, record_validator))
    for path in _files(root, "examples/artifact/invalid"):
        fixture = path.relative_to(root).as_posix()
        fixture_lines.append("%s %s" % (fixture, sha256_file(path)))
        record(fixture, run_manifest_file(path, manifest_validator))
    for kind in ("valid", "invalid-rule"):
        for tree in _dirs(root, "examples/artifact/" + kind):
            fixture = tree.relative_to(root).as_posix()
            for sub in sorted(p for p in tree.rglob("*") if p.is_file()):
                fixture_lines.append("%s %s" % (sub.relative_to(root).as_posix(), sha256_file(sub)))
            outcome, info, manifest = run_tree(tree, manifest_validator, record_validator)
            record(fixture, outcome)
            if kind == "valid" and manifest is not None:
                digests[fixture] = info["artifact_digest"]
                manifests.append((fixture, manifest))
    identity = artifact_rules.check_identity(manifests)
    record("fixture-set/artifact-identity", {"stage": "rules", "codes": identity} if identity else dict(PASS))

    generated = []
    with tempfile.TemporaryDirectory() as workdir:
        for fixture, outcome in _generated_cases(workdir, root, record_validator, manifest_validator):
            generated.append(fixture)
            record(fixture, outcome)

    for source, want_ns in CONVERSION_CASES:
        try:
            actual = {"stage": "pass", "codes": [record_rules.ms_to_ns(float(source))]}
        except ValueError:
            actual = {"stage": "rejected", "codes": []}
        want = {"stage": "pass", "codes": [want_ns]} if want_ns is not None else {"stage": "rejected", "codes": []}
        results.append({"fixture": "conversion/now_ms=" + source, "expected": want, "actual": actual,
                        "pass": want == actual})

    results.sort(key=lambda r: r["fixture"])
    ids = {r["fixture"] for r in results}
    unlisted = sorted(set(expected_all) - ids)
    passed = sum(1 for r in results if r["pass"])
    on_disk = len(fixture_lines) and sum(1 for r in results if r["fixture"].startswith("examples/"))
    return {
        "report_version": REPORT_VERSION,
        "scope": SCOPE,
        "evidence": "SIMULATION_ONLY",
        "stages": ["parse", "schema", "rules"],
        "contract_files": {rel: sha256_file(root / rel) for rel in CONTRACT_FILES},
        "contract_version_family": {"scenario_record": "1.0.x", "artifact_manifest": "1.0.x"},
        "version_family_check": ("the schema family check only: the version patterns of the two schemas are compared "
                                 "with the family this suite was written for (fixture contract/version-patterns); it "
                                 "is not an inventory of the versions found in every fixture"),
        "environment": {"jsonschema": validator_version()},
        "fixture_set": {"on_disk_count": on_disk, "generated": sorted(generated),
                        "id": hashlib.sha256(("\n".join(sorted(fixture_lines)) + "\n").encode()).hexdigest()},
        "artifact_digests": digests,
        "expected_without_fixture": unlisted,
        "results": results,
        "summary": {"passed": passed, "failed": len(results) - passed + len(unlisted)},
    }


def report_bytes(report):
    return (json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")

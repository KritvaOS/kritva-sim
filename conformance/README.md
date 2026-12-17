# SIM contract conformance suite (KOS-SIM-004)

Executable checks for the two SIM-owned contracts: the scenario and replay record (`contract/SCENARIO_RECORD_CONTRACT.md`, KOS-SIM-002) and the simulation artifact manifest (`contract/ARTIFACT_INTERFACE_CONTRACT.md`, KOS-SIM-003).

**Scope.** It validates contracts only. It makes no claim that any simulator backend or any physical hardware conforms to anything. All evidence is simulation only (DEP-004). It builds no simulator.

## Run it locally

From the repository root, with Python 3.10 or later (CI and the reference environment use 3.12):

```
pip install -r conformance/requirements.txt
python -m unittest discover -s conformance/tests -t .
python -m conformance
```

`python -m conformance` prints the conformance report as JSON and exits 0 only if every fixture behaves as expected. Add `--out FILE` to also write it to a file. `make conformance` runs the last two steps; it does not install the packages, so run the `pip install` step first (preferably in a virtual environment).

Only the JSON Schema checks need a package (`jsonschema`, pinned together with its dependencies in `conformance/requirements.txt`). Every contract rule is plain standard library. The suite is deterministic: no clock, no randomness, no network, sorted output.

## Stages

Every fixture goes through the same stages in order and stops at the first one it fails; later stages never run for it, so a fixture cannot pass for the wrong reason.

1. **parse**: strict JSON (UTF-8, no byte order mark, no duplicate keys, no `NaN` or infinities, no number that overflows binary64 such as `1e400`, no lone UTF-16 surrogate escape such as `"\ud800"`, nesting at most 64 arrays or objects deep). Code: `duplicate-key`, `non-finite` (also for `1e400`), `byte-order-mark`, `not-utf8`, `lone-surrogate`, `invalid-json` (also for nesting deeper than 64 and an integer too long to convert) or `unreadable`. The loader raises nothing but these codes, and a fuzz test with fixed seeds checks that no input makes the loader, the artifact checks or the runner raise.
2. **schema**: JSON Schema 2020-12. Code: an error identity `INSTANCE_PATH#keyword`, for example `/inputs/0/at#type`. Messages are never used.
3. **rules**: the contract rules a schema cannot express (record and artifact rules below). Code: a rule code such as `R_SEQUENCE_INPUTS` or `A_UNLISTED_FILE`.

For an artifact tree the manifest goes through parse and schema first; the artifact rules run only on a schema-valid manifest. Every listed path is read through `read_regular`: each component is checked with `lstat` (no symbolic link, directories for intermediate components, a regular file at the end), the final open uses `O_NOFOLLOW` where available, and the opened descriptor must be the same regular file `lstat` reported. A link is never followed. A tree that is modified while the suite runs is not defended against beyond that check.

## What is checked

- **Schemas.** Every fixture is validated against `contract/scenario-record.schema.json` or `contract/artifact-manifest.schema.json`. The expected outcome for a rejected fixture is the sorted set of error identities (instance path plus keyword), so a test says where and why a fixture fails. Each schema-invalid fixture is built to break one thing.
- **Record rules** (record contract section 8): contiguous sequences, non-decreasing time, unique input, output and stream ids, `caused_by` references, and the Motion float-millisecond conversion (section 4) including its boundary cases. The conversion uses CPython's `repr` digits as the shortest round-trip decimal; that is a tested assumption (seeded property tests plus the boundary cases), not an independent RFC 8785 number serializer.
- **Artifact rules** (artifact contract sections 4, 5, 9 and 11): closed-world inventory, raw-byte SHA-256 and size, record cross-checks (id, version, evidence, contract version), record reference resolution against the artifact root, unique record ids, case-colliding paths, and the artifact digest (SHA-256 of the RFC 8785 canonical manifest, computed with the subset described under "Canonical form" below). A listed file that does not exist gives `A_MISSING_FILE`; one that exists but cannot be read (permission denied, an I/O error) gives `A_FILE_UNREADABLE`, so an environment problem is not reported as a gap in the inventory. The rule that one `artifact_id` + `artifact_version` maps to one manifest digest is checked only as a consistency check across the fixture set (`fixture-set/artifact-identity`); a registry that enforces it globally does not exist.
- **Evidence classification** (artifact contract section 9, code `A_EVIDENCE_CLAIM`): no manifest text field (`artifact_id`, `producer.name`, `producer.version`, each `record_id`, each file `role`, each `limitations` entry) may present the artifact as physical, hardware-validated, certified or safety evidence. The check is lexical: a clause that contains a claim term (`certif*`, `hardware validated/verified/tested`, `physical(ly) validated/verified/tested/evidence`, `safety validated/verified/tested/evidence/approved/rated`) fails unless a negation (`no`, `not`, `never`, `without`, `nor`, `neither`, `non`, `...n't`) comes before the term in the same clause. So "Not safety certified" and "Simulation only; not physical or safety validation" pass, and "Hardware-validated and safety certified on a physical robot" fails (fixture `invalid-rule/11-rule-physical-or-certified-claim`). It cannot judge meaning: a claim worded without these terms passes, and record files are not checked.
- **Tree profile.** Symbolic links, other non-regular entries, ASCII case collisions and empty directories cannot be stored portably in git, so they are generated in a temporary directory at run time.

## Canonical form (RFC 8785 subset)

`conformance/canonical.py` implements the part of RFC 8785 (JSON Canonicalization Scheme) that a manifest needs, not the whole RFC. Inside this subset its output is the same as a full RFC 8785 implementation; outside it, `canonicalize` raises `ValueError` and writes nothing, so it never produces a digest a full implementation would not produce.

- **Implemented:** objects, with members ordered by the UTF-16 code units of their names (RFC section 3.2.3); arrays; strings, with the section 3.2.2.2 escapes (`\b`, `\t`, `\n`, `\f`, `\r`, `\"`, `\\`, other control characters as lower-case `\u00xx`, every other character written as itself in UTF-8); `true`, `false` and `null`; integers with magnitude at most 2^53 - 1, and integral floats in that range such as `76.0` or `-0.0`, written as their digits (`76`, `0`); no whitespace.
- **Not implemented:** the section 3.2.2.3 number serializer (ECMAScript `Number::toString`), so non-integral numbers such as `1.5` and numbers with magnitude above 2^53 - 1 are refused. A schema-valid manifest holds neither: its only numbers are `size_bytes` values, bounded at 2^53 - 1.
- **Input:** RFC 8785 requires I-JSON. The strict loader enforces the parts that matter here (no duplicate names, no lone surrogates, no non-finite numbers) before anything is canonicalized.

The record contract's Motion float-millisecond conversion does need RFC 8785 number digits; it is handled separately (see "Record rules" above) and does not use `canonicalize`. `conformance/tests/test_canonical_subset.py` pins the subset, including the RFC's own string and sorting examples.

## Fixtures and expectations

Fixtures are the files under `examples/`. `conformance/expected.json` records, for each fixture, the expected stage (`pass`, `schema` or `rules`) and the failing keywords or rule codes. A new fixture without an entry, or an entry without a fixture, makes the run fail.

## The report

The report contract is this section; there is no JSON Schema for it yet (`report_version` is the evolution point). It is one JSON object, UTF-8, two-space indent, sorted keys, no timestamps and no machine data other than the validator version, so the same inputs give the same bytes:

- `report_version` (string), `scope` (string, see below), `evidence` (`SIMULATION_ONLY`) and `stages` (the three stage names).
- `contract_version_family`: `1.0.x` for both contracts, and `version_family_check`, which says that this is only the schema family check: the version patterns of the two schemas are compared with the family the suite was written for (fixture `contract/version-patterns`), not an inventory of the versions found in every fixture. `contract_files`: SHA-256 of the four contract files, which pins the exact contract text that was checked.
- `environment`: `{jsonschema: version}`.
- `fixture_set`: `on_disk_count` (fixtures stored in the repository; generated and conversion cases are separate rows in `results`), the names of the `generated` cases, and `id`, the SHA-256 of the sorted `path sha256` lines of every fixture file.
- `artifact_digests`: the artifact digest of each valid reference tree.
- `results`: sorted by fixture name; each has `fixture` (string), `expected` and `actual` (`{stage, codes}`, where `stage` is `pass`, `parse`, `schema`, `rules` or, for conversion cases, `rejected`) and `pass` (boolean). Conversion cases appear as `conversion/now_ms=...`.
- `summary`: `passed` and `failed`. `expected_without_fixture` lists expectation entries with no fixture and counts as failures.

`scope` says: contracts only; the report does not establish simulator-backend correctness, physical-hardware equivalence, safety validation, producer authenticity or the acceptance of any task; a pass means the implemented checks passed for this fixture set and is not proof of exhaustive correctness. Artifact digests are integrity identifiers, not authenticity certificates. A passing report is not an acceptance decision.

In CI the `conformance` workflow (`.github/workflows/conformance.yml`) runs on every pull request, every push to `main` and on manual dispatch, with no path filter, and keeps the report it writes with `--out` as the run's `conformance-report` artifact, also when the run fails. The artifact is kept for the repository's artifact retention period; it is a copy of the report, not a signed record.

## Adding a fixture

Add the file or tree under `examples/`, run `python -m conformance`, check that the actual outcome is the one you intend, and add it to `conformance/expected.json`.

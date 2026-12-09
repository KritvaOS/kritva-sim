# KOS-SIM-004 evidence record: contract conformance suite and reference fixtures

**Task:** KOS-SIM-004 (see `../TASKS.md`). **Owner:** Dinesh. **Status:** ACCEPTED by the Owner on 2026-12-09 (recorded in kritva-program DECISIONS.md); draft merged in kritva-sim #10, review follow-up merged in #11; approved to start by the Owner on 2026-12-08 (kritva-program PR #271). Software and simulation evidence only (DEP-004). No baseline change and no weight.

## 1. What is delivered

| Item | Path |
|---|---|
| Suite (Python, standard library plus the pinned `jsonschema`) | `conformance/` (`canonical.py`, `schema_check.py`, `record_rules.py`, `artifact_rules.py`, `runner.py`, `__main__.py`) |
| Expected outcome of every fixture | `conformance/expected.json` |
| Unit tests (25) | `conformance/tests/test_conformance.py` |
| Documented local command and report description | `conformance/README.md`, `Makefile` |
| Pinned dependency | `conformance/requirements.txt` (`jsonschema==4.26.0` and its dependencies, all pinned) |
| CI workflow (pull requests that touch the contracts, examples or suite; manual run) | `.github/workflows/conformance.yml` |
| Reference fixtures | the existing `examples/` trees of KOS-SIM-002 and KOS-SIM-003; eleven more cases are generated at run time because git cannot store them portably (links, FIFO, case collision, duplicate record id) or are deliberately malformed bytes (duplicate key, NaN, byte order mark, bad UTF-8) |

The suite checks contracts only. It selects no simulator backend, builds no simulator and makes no claim about physical hardware.

## 2. Acceptance criteria cross-check

| Criterion | Where met |
|---|---|
| 1. Schema and manifest validation cover valid and invalid fixtures | the runner validates 28 record fixtures, 17 manifest fixtures and 13 artifact trees against the two schemas; the expectation is the stage and the failing error identities (instance path plus keyword) |
| 2. Required-field, type, version, compatibility and integrity-reference failures are tested | fixtures and `SchemaTests` (`required`, `type`, `pattern` on versions, `additionalProperties`, `const`); integrity (digest, size, missing, unlisted, reference not in files, wrong path base) in the `invalid-rule` trees and `ArtifactRuleTests` |
| 3. Replay record validation covers timebase, seeds, inputs, outputs and version metadata | schema-invalid and rule-invalid record fixtures for each (clock domain and unit, seed rules, uint64 bounds, sequence, time order, ids, `caused_by`, payload or digest, record version); the float-ms conversion table |
| 4. The simulation-only label is required and validated | `SchemaTests.test_evidence_label_is_required`, fixtures 01 to 03 of `examples/invalid`, manifest fixtures 01 and 02, `A_EVIDENCE_MISMATCH` |
| 5. Deterministic and runnable through a documented local command | `python -m conformance` and the unit test command in `conformance/README.md`; a test compares two runs byte for byte |
| 6. A conformance report identifies contract version, fixture set and pass/fail results | the report carries `contract_version_family` (with `version_family_check`), the SHA-256 of the four contract files, the fixture set id and count, and per-fixture results |
| 7. Contracts only, no backend or hardware claim | the `scope` sentence in every report, a test that checks it, and the README |

## 3. Result of the last local run

`python -m conformance`: 82 results, 82 passed, 0 failed. Fixture set id `99e1bedf9873b29816e391aa6ab70a7f3c5618cbb3e80bdf3bb6d365f94e223a` (58 on-disk fixtures; 11 generated cases, 11 conversion cases, the version-pattern check and the fixture-set identity check). 25 unit tests passed. Contract file digests are in the report.

## 4. Reviews (advisory; the Owner decides)

| Review | Reviewer | Result |
|---|---|---|
| Design review before drafting (2026-12-09) | ChatGPT | Direction approved with two blocking points, both applied: explicit stages in a fixed order with later stages never running after a failure, and links detected before any read; and the float-ms conversion tested to use the shortest round-trip digits (property tests over 3000 seeded random binary64 values, a check that CPython uses short repr, and all published boundary cases). Non-blocking points applied: error identities of instance path plus keyword instead of keywords alone, single-failure fixtures, all dependencies pinned, duplicate record id and duplicate path tests, the artifact id and version identity check as a fixture-set consistency check only, a narrower report scope sentence, the report as documented text rather than a schema, the workflow file added to its own path filter and actions pinned to commit SHAs. The unique `record_id` rule was already added to the artifact contract in kritva-sim #9, so the suite tests the accepted text. |
| Post-merge review of #10 | ChatGPT | One blocking finding: listed paths were opened by path after a tree scan, without a component-by-component link check. Addressed by `read_regular` (lstat of every component, `O_NOFOLLOW`, descriptor identity check) and tests for a symlinked intermediate directory, a final symlink, a directory, a FIFO and unsafe path forms. Non-blocking: the report keys `contract_versions` and `checked_by` were renamed to `contract_version_family` and `version_family_check` and described as the schema family check only; `fixture_set.count` became `on_disk_count`; the repr equivalence is described as a tested CPython assumption; the reference environment is stated as Python 3.12. No finding touched scope. |

## 5. Limits

- The expected failure of a schema-invalid fixture is the set of error identities (instance path plus keyword). They depend on the `jsonschema` version; it and its dependencies are pinned, and the version is in the report.
- A race between the link check and the open is narrowed (descriptor identity check) but not eliminated; the suite is meant for static fixture trees.
- The conversion relies on CPython `repr` giving the shortest round-trip digits; it is tested, not proved.
- The artifact canonicalizer handles only what a manifest holds (objects, arrays, strings, integers, booleans, null) and rejects floats; it is not a full RFC 8785 implementation.
- The suite has run only in the drafting environment (Python 3.13) and, when the workflow runs, in CI (Python 3.12). Windows and case-insensitive filesystems have not been exercised; the case-collision rule is tested on paths, not on a case-insensitive disk.
- The workflow pins its actions to commit SHAs resolved when the PR was created. A path-filtered workflow that is skipped can leave a required status check pending; check the branch protection settings before making this check required.

## 6. Exclusions

No simulator, no backend selection, no baseline or weight, no SW-DEMO-07 mapping, no physical or safety claim, no SDK adapter. The `planning/TASKS.md` status cells for KOS-SIM-003 and KOS-SIM-004 change in one later PR after acceptance.

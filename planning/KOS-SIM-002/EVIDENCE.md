# KOS-SIM-002 evidence record: portable scenario and replay record contract

**Task:** KOS-SIM-002 (see `../TASKS.md`). **Owner:** Dinesh. **Status:** ACCEPTED by the Owner on 2026-12-08, recorded in kritva-program D-215 (kritva-program PR #270). Software and simulation evidence only (DEP-004). No baseline change and no weight; the estimate in `../TASKS.md` is not credit.

## 1. What was delivered

| Item | Path | Merged in |
|---|---|---|
| Contract (draft v1.0.x) | `contract/SCENARIO_RECORD_CONTRACT.md` | kritva-sim #4, revised in #5 |
| JSON Schema 2020-12 | `contract/scenario-record.schema.json` | #4, revised in #5 |
| Valid examples (3) | `examples/valid/` | #4, revised in #5 |
| Schema-invalid examples (21) | `examples/invalid/` | #4, extended in #5 |
| Rule-invalid examples (4, accepted by the schema, rejected by contract section 8) | `examples/invalid-rule/` | #4 |
| Task status cells | `../TASKS.md` | #6 |

Documentation and schema only. No simulator, no backend selection, no validator (executable checks are KOS-SIM-004).

## 2. Acceptance criteria cross-check

| Criterion (from `../TASKS.md`) | Where met |
|---|---|
| 1. Versioned schema with required fields, types, constraints, compatibility | `scenario-record.schema.json`; contract sections 3 and 9 |
| 2. Deterministic, unambiguous timebase and seeds | contract sections 4 and 5 (decimal-string uint64, clock domain and clock id, exact Motion float-ms conversion via RFC 8785 number serialization) |
| 3. Stable references and serialization rules | contract sections 2 and 6 (ids, sequence, `caused_by`, RFC 8785) |
| 4. Version and mandatory simulation-only label | `evidence` constant `SIMULATION_ONLY`; `record_version` |
| 5. Valid and invalid examples | `examples/valid`, `examples/invalid`, `examples/invalid-rule` |
| 6. Checked against the inventoried Motion journal semantics, no parallel semantics | contract section 10 table. Motion `stores/journal.py` was read directly during review; it showed that the journal also holds a backend description used to build the replay engine, which the KOS-SIM-001 inventory had not listed. The contract carries it as optional `replay_context` and states that a record without it is not enough to rebuild a Motion replay. |

SIM additions that are not Motion semantics and are labelled as such in the contract: `id`, `caused_by`, `compare`, the time base object, the seed records and artifact references.

## 3. Reviews (advisory; the Owner decides)

| Review | Reviewer | Result |
|---|---|---|
| Design review before drafting (2026-12-08) | ChatGPT | Direction approved. Adopted: decimal-string timestamps and seeds, three clock domains plus a clock id, exact-conversion rule for Motion float ms, RFC 8785, no validator in this task. |
| Post-merge review of #4 | ChatGPT | Follow-up corrections: replay context, normative float-ms conversion, compatibility rules, `effective_seed` as producer-asserted, stricter `relative_path`. One finding about a NONE seed in a valid example was checked against the file and found not to apply. All others applied in #5. |
| Post-merge review of #5 | ChatGPT | No blocking findings. |

Two smaller wording points from the #4 review were not applied and were not raised again: section 1 says a record can be replayed or compared against (generous without `replay_context`), and the digest representation of an output is signalled only by `kind`. They can be revisited when KOS-SIM-004 exercises the contract.

## 4. Checks run and their limits

- The schema was checked as valid JSON Schema 2020-12 and every example was validated with Python `jsonschema`: all valid examples accepted, all schema-invalid examples rejected, rule-invalid examples accepted by the schema as intended.
- No test suite exists for this task. No executable validator exists; the contract rules in section 8 of the contract are not machine-checked yet.
- The Motion journal was read at the pinned commit of KOS-SIM-001; no Motion tests were run for this task.

## 5. Integrity of the main deliverables

sha256 of the files as drafted (verify with `sha256sum`):

- `contract/SCENARIO_RECORD_CONTRACT.md` `68e40bccd8284a9b03f1da9225aea0737887bc42b55e78052920e027db6e889d`
- `contract/scenario-record.schema.json` `4d96d4894fb9181c3131abd7d8112ba411ceda23a31cb2fb40fc5812e3fd0d75`

The digests above were refreshed when the task status line in the contract header changed from PROPOSED to ACCEPTED; the contract rules themselves did not change.

## 6. Exclusions

No physics engine or simulator backend selection, no baseline or weight, no SW-DEMO-07 mapping, no physical or safety claim, no SDK adapter. KOS-SIM-003 and KOS-SIM-004 are separate tasks.

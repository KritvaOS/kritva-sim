# KOS-SIM-003 evidence record: simulation artifact interface, manifest and versioning

**Task:** KOS-SIM-003 (see `../TASKS.md`). **Owner:** Dinesh. **Status:** ACCEPTED by the Owner on 2026-12-09 (recorded in kritva-program DECISIONS.md). Approved to start by the Owner on 2026-12-08 (kritva-program PR #271); the draft merged in kritva-sim #7 before its advisory review, and the review follow-up merged in kritva-sim #9. Software and simulation evidence only (DEP-004). No baseline change and no weight.

## 1. What is delivered (draft merged in kritva-sim #7, revised by the review follow-up)

| Item | Path |
|---|---|
| Contract (draft v1.0.x) | `contract/ARTIFACT_INTERFACE_CONTRACT.md` |
| Manifest JSON Schema 2020-12 | `contract/artifact-manifest.schema.json` |
| Valid artifact trees (3) | `examples/artifact/valid/` |
| Schema-invalid manifests (17) | `examples/artifact/invalid/` |
| Rule-invalid artifact trees (10, manifest accepted by the schema, rejected by contract section 11) | `examples/artifact/invalid-rule/` |

Documentation and schema only. The follow-up changes the contract text only; the schema and examples are unchanged. No backend, no archive format, no signature scheme and no validator (executable checks are KOS-SIM-004).

## 2. Acceptance criteria cross-check

The per-criterion table is in section 12 of the contract. In short: responsibilities and lifecycle (sections 6 and 7), identity, manifest fields and integrity references (2 to 4), versioning and compatibility (3 and 8), record references and the path resolution algorithm (5 and 11), the mandatory simulation-only label (2 and 9), no engine, backend or runtime selected (10), and valid and invalid examples (the three example directories).

It builds on the accepted KOS-SIM-002 scenario record contract and does not change it. The two relative-path bases (manifest root for the manifest, the record file's directory for a record's own references) are reconciled by an explicit resolution algorithm.

## 3. Reviews (advisory; the Owner decides)

| Review | Reviewer | Result |
|---|---|---|
| Design review before drafting (2026-12-08) | ChatGPT | Direction approved. Adopted: closed-world inventory, explicit path resolution, exact contract versions, one manifest digest per artifact id and version, lifecycle outside the manifest, evidence wording rule that bans claims rather than words. |
| Post-merge review of #7 | ChatGPT | One blocking and several non-blocking findings, all addressed in the follow-up: the artifact tree was not filesystem-independent (symbolic links, case-insensitive path collisions, empty directories), so a tree profile was added; file metadata and array ordering were stated; the 2^53-1 bound of `size_bytes` was documented; `media_type` was stated to be declared metadata, not verified content. No finding touched backend or scope selection. |

## 4. Checks run and their limits

- The schema was checked as valid JSON Schema 2020-12. The tree-profile violations have no fixture because git cannot store them portably; KOS-SIM-004 should generate them at test time. The 3 valid manifests pass the schema and the 17 invalid manifests are rejected.
- A throwaway script, not part of this repository, confirmed that the 3 valid trees satisfy the contract rules and that each of the 10 rule-invalid trees breaks one. Its executable form is KOS-SIM-004.
- No test suite or validator exists for this task.

## 5. Integrity of the main deliverables

sha256 of the files as drafted (verify with `sha256sum`):

- `contract/ARTIFACT_INTERFACE_CONTRACT.md` `a11a637f9293056bcec3e036162550147ed28bb910f070fb8e9a74f169a661b2` (after the follow-up)
- `contract/artifact-manifest.schema.json` `f5c8110ae8c1337928392f2b808cbb0d810ece53621574cbaf7d6f3edfa72e46`

The digests above were refreshed when the task status line in the contract header changed from PROPOSED to ACCEPTED; the contract rules themselves did not change.

## 6. Exclusions

No physics engine or simulator backend selection, no archive or transport format, no signing, no registry, no SDK adapter, no baseline or weight, no SW-DEMO-07 mapping, no physical or safety claim.

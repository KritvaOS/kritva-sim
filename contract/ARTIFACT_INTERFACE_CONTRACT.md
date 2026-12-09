# SIM simulation artifact interface contract (version 1.0.x, DRAFT)

**Task:** KOS-SIM-003 (approved to start by the Owner as a draft; PROPOSED; not accepted; acceptance is the Owner's). **Decision basis:** D-206 (SIM owns the artifact interface and one portable scenario and replay record). **Builds on:** the accepted KOS-SIM-002 scenario record contract (`SCENARIO_RECORD_CONTRACT.md`, `scenario-record.schema.json`, version 1.0.x). **Evidence:** every artifact is simulation only. This contract is documentation and a JSON Schema. It selects no physics engine, simulator backend, runtime, archive format or signing scheme, and it contains no validator (executable checks belong to KOS-SIM-004).

Machine-readable form: `artifact-manifest.schema.json` (JSON Schema 2020-12). Examples: `../examples/artifact/valid/`, `../examples/artifact/invalid/` (manifests the schema rejects) and `../examples/artifact/invalid-rule/` (artifact trees whose manifest the schema accepts but which break a rule in section 11).

## 1. What an artifact is

A simulation artifact is a directory tree whose root holds one `manifest.json`. The manifest inventories every other file in the tree, binds each to a SHA-256 digest, and names the scenario and replay records (KOS-SIM-002) the artifact carries. How a tree is stored or moved (zip, tar, OCI, a file share) is not part of this contract and no format is selected. Anything that restores the exact tree and bytes is a valid transport.

## 2. Manifest

`manifest.json` is UTF-8 JSON. Conventions are those of the record contract: RFC 8785 canonical form for any digest taken over it, no duplicate keys, no `NaN` or infinities, unknown fields rejected, `SIMULATION_ONLY` mandatory, relative paths of non-empty ASCII segments `[A-Za-z0-9._-]` that do not begin with `.`.

| Field | Meaning |
|---|---|
| `manifest_version` | Version of this manifest contract, `1.0.x`. |
| `artifact_id` | Producer-chosen name, 1 to 128 characters from `A-Z a-z 0-9 . _ -`, starting alphanumeric. |
| `artifact_version` | Producer-controlled content version, `MAJOR.MINOR.PATCH` with three numeric components and no pre-release or build suffix (a restricted form, not full SemVer 2.0). It says nothing about any contract version. |
| `evidence` | The constant `SIMULATION_ONLY`. |
| `producer` | `{name, version}`, free-form identification. It names what produced the tree and states nothing about that tool's conformance, fidelity or suitability. It is not a backend selection. |
| `contract_versions` | `{scenario_record}`: the exact record contract version (`1.0.N`, no wildcard) that every record in the artifact uses. |
| `records` | One or more `{record_id, record_version, relative_path, sha256, size_bytes, media_type}`; `media_type` is `application/json`. |
| `files` | Zero or more `{role, relative_path, sha256, size_bytes, media_type}` for supporting files (scripts, tables, logs). |

`size_bytes` is a JSON integer from 0 to 9007199254740991 (2^53-1), the largest value every JSON implementation reads exactly. A file larger than that cannot be listed in version 1.0 of this contract. `media_type` is declared metadata only: it is not proof of content format, and a consumer must not infer parseability or trust from it or from a file extension. Record files must in fact parse as UTF-8 JSON and conform to the record contract, whatever the manifest says.
| `limitations` | Optional list of short caveat strings. They may add caveats and never weaken the evidence label (section 9). |

There are no timestamps, so identical content gives identical bytes. There is no signature field and no lifecycle state (sections 4 and 6).

## 3. Identities and versions

Four versions are kept apart and none replaces another: `manifest_version` (this contract), `contract_versions.scenario_record` (the record contract in use), each record's own `record_version`, and `artifact_version` (content revision chosen by the producer). Each record's `record_version`, in the manifest and in the record file, must equal `contract_versions.scenario_record`. The pair `artifact_id` + `artifact_version` identifies one published artifact and maps to exactly one manifest digest after publication; seeing the same pair with a different digest is an integrity and governance violation, not a new version.

## 4. Integrity

- Every `records` and `files` entry carries the SHA-256 of that file's raw bytes (lower-case hex) and its size in bytes. Raw bytes are used for records too, so any whitespace or encoding change is detected. The record's own canonical form is not used for file integrity.
- The manifest holds no digest of itself. The **artifact digest** is the SHA-256 of the manifest's RFC 8785 canonical form. A consumer may be handed it out-of-band to pin exactly one artifact. The canonical digest identifies the manifest; the per-file digests identify the files. Neither proves who produced the artifact: this version defines no signature, and a digest alone gives integrity against accidents, not authenticity.

## 5. Inventory and path resolution

**Closed world.** Every file in the tree except `manifest.json` appears exactly once in `records` or `files`, and every listed path exists. An unlisted file, a missing file or a path listed twice is an error. `manifest.json` itself is never listed. A consumer never uses a file that is not in the inventory.

**Tree profile.** The logical rules above are made portable across filesystems by these rules, which apply to the tree as stored and to the tree as restored by any transport:

- Only regular files and directories exist in the tree. A symbolic link, device, socket, FIFO or any other non-regular entry makes the artifact invalid, whether or not it is listed. Every listed path resolves to exactly one regular file beneath the artifact root. Hard links are a storage detail: identity is by path and bytes, and each path is verified on its own.
- No two inventory paths (across `records` and `files` together) may be equal after ASCII case folding (`A-Z` to `a-z`). Such artifacts cannot be restored faithfully on a case-insensitive filesystem and are invalid. This is a collision check only: path comparison everywhere else stays exact and case-sensitive, a consumer never folds a path to make it match, and the record contract's byte-for-byte comparison is unchanged.
- Empty directories carry no meaning. A consumer ignores them and a producer should not rely on them. A directory that holds a non-regular entry is still invalid.
- File mode, owner, timestamps, extended attributes and directory metadata are outside the artifact identity and are neither hashed nor required to be preserved.
- `records` and `files` are semantically unordered lists, and a consumer must not depend on their order. Because the artifact digest is taken over the canonical manifest, the order is part of the digest, so producers write each array sorted by `relative_path` in ascending bytewise order, which is also what makes a manifest reproducible.

**Manifest paths** (`relative_path` in `records` and `files`) are relative to the directory that holds `manifest.json` (the artifact root).

**Record reference paths** (`artifact_refs[].relative_path` inside a record, record contract section 7) are relative to the directory that holds that record file. They are resolved as follows:

1. Join the directory of the record file (relative to the artifact root) with the reference path.
2. Normalize `.` and `..` segments. The record contract already forbids them in the reference itself; the check is repeated on the result.
3. If the result leaves the artifact root, the artifact is invalid.
4. The result is a path relative to the artifact root. It must equal, exactly, the `relative_path` of one entry in `files`, and that entry's `sha256` must equal the reference's `sha256`.

Both path bases are therefore resolved to artifact-root-relative paths before they are compared. Treating a record-relative path as if it were manifest-relative is the common mistake and is covered by an `invalid-rule` example. The record contract needs no change.

## 6. Lifecycle

The lifecycle is contract text. It is not stored in the manifest, because storing it would change the bytes of a published artifact.

- **DRAFT**: the producer is still building the tree. Not consumable.
- **PUBLISHED**: the tree and manifest are immutable. The pair `artifact_id` + `artifact_version` never again refers to different bytes, and any change is a new `artifact_version`.
- **SUPERSEDED**: a later `artifact_version` exists. The artifact stays valid evidence for what it recorded.
- **WITHDRAWN**: the producer states the artifact must not be used. The reason is recorded outside the artifact, and the tree is kept as history.

Where SUPERSEDED and WITHDRAWN are recorded (a registry, distribution metadata, a notice) is not defined in this version. A consumer cannot learn either state from an immutable manifest alone and must not guess it.

## 7. Responsibilities

**Producer.** Build the tree and manifest; compute every digest and size; list every file once; use no absolute paths and no URLs; set `SIMULATION_ONLY` on the manifest and every record; state limitations; keep published versions immutable; never reuse an `artifact_id` + `artifact_version` for different content.

**Consumer.** Validate the manifest against the schema; reject unknown manifest majors, higher minors it does not support, unknown fields and unknown enum values (the compatibility policy of the record contract); verify the closed-world inventory, every digest and every size; validate each record against its contract and run the cross-checks in section 11; never fetch a URL; never treat the artifact as physical or safety evidence.

**Later consumers.** The SDK adapter (KOS-SDK-006) and the V2-M5 consumers are later consumers of this interface. This contract defines no adapter and no consumer behaviour beyond the rules above.

## 8. Compatibility

The policy is the one in the record contract section 9: patch changes keep the accepted set and meaning, a minor adds optional fields or enum values and is a new schema file, a major is incompatible. A consumer implements one schema version, always rejects unknown fields, unknown enum values, a different major and a higher minor than it supports, and producers emit the lowest version that carries their data. No forward compatibility is promised.

## 9. Evidence classification

`evidence` is the required constant `SIMULATION_ONLY` in the manifest and in every record, and the two must be equal. Nothing else can stand in for it, including `limitations`. No field name or value may present the artifact as physical, hardware-validated, certified or safety evidence. The rule bans such claims, not the words: a limitation may say, for example, that no physical or safety validation took place. This is simulation evidence only (DEP-004).

## 10. What this contract does not do

No physics engine, simulator backend (Gazebo, MuJoCo, Renode or any other), simulator runtime or archive format is selected or implied. The producer field identifies and does not endorse. No signature or authenticity scheme, no registry, no SDK adapter, no validator or conformance suite (KOS-SIM-004), no baseline or weight, no SW-DEMO-07 mapping and no physical or safety claim. Motion S1, the Sense generator and Community mock transport are not reimplemented.

## 11. Rules the schema cannot express

A conforming consumer also checks, and the `invalid-rule` examples show each of those that can be stored portably: file digest and size equal the manifest entry; the inventory is closed (no unlisted file, no missing file, no duplicate path, and no two paths that differ only by ASCII case); the tree has no symbolic link or other non-regular entry; `record_id` values are unique across `records`; each record's `record_id`, `record_version` and `evidence` equal its manifest entry (and the manifest `evidence`); each record's version equals `contract_versions.scenario_record`; every record `artifact_ref` resolves by the section 5 algorithm to a `files` entry with the same `sha256`; the record itself conforms to the record contract including its own rules (record contract section 8); and the pair `artifact_id` + `artifact_version` has only one manifest digest.

## 12. KOS-SIM-003 acceptance criteria cross-check

| Criterion | Where |
|---|---|
| 1. Responsibilities and lifecycle | sections 6 and 7 |
| 2. Identity, metadata, manifest fields, integrity references | sections 2, 3 and 4 |
| 3. Versioning and compatibility explicit | sections 3 and 8 |
| 4. Unambiguous, portable record references | sections 2, 5 and 11 |
| 5. Mandatory simulation-only classification | sections 2 and 9 |
| 6. No engine, backend or runtime selected | section 10 |
| 7. Valid and invalid examples | `examples/artifact/valid` (3), `invalid` (17), `invalid-rule` (10) |

Checks run while drafting: the schema is valid JSON Schema 2020-12; the 3 valid manifests pass the schema; the 17 invalid manifests are rejected; a throwaway script (not part of this repository) confirmed that the 3 valid trees satisfy and each of the 10 `invalid-rule` trees violates the section 11 rules. The executable form of those checks is KOS-SIM-004's job.

The tree-profile violations (a symbolic link, two paths that differ only by case) have no fixture in this repository, because a git checkout on a case-insensitive filesystem or with symlink support turned off cannot store them faithfully. KOS-SIM-004 should generate them in a temporary directory at test time.

Revision note: the tree profile, the `size_bytes` bound, the `media_type` statement and the array-order rule in sections 2 and 5 were added after the draft merged in kritva-sim #7, in response to a post-merge advisory review and before any acceptance, so the contract version stays `1.0.x`.

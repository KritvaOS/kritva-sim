# SIM scenario and replay record contract (version 1.0.x, DRAFT)

**Task:** KOS-SIM-002 (ACCEPTED by the Owner on 2026-12-08; see planning/KOS-SIM-002/EVIDENCE.md). **Decision basis:** D-206 (SIM owns the artifact interface and one portable scenario and replay record that reuses Motion input-journal semantics; no simulator is built first). **Evidence:** every record is simulation only. This contract is documentation and a JSON Schema. It contains no simulator, no runtime code, no validator (executable checks belong to KOS-SIM-004, which was not yet approved when this contract was written; it was later accepted, kritva-program approval A915) and no claim about physical behaviour.

Machine-readable form: `scenario-record.schema.json` (JSON Schema 2020-12). Examples: `../examples/valid/`, `../examples/invalid/` (rejected by the schema) and `../examples/invalid-rule/` (accepted by the schema, rejected by the rules in section 8).

## 1. What a record is

One record is one JSON document that captures a simulation scenario so that another party can replay it or compare against it: the declared time base, the random seeds, the ordered inputs with their outcomes, the observed outputs, and references to supporting files. SIM owns this format. Motion, Sense and Community keep their own implementations and their own fault vocabularies (KOS-SIM-001 inventory, sections 5 and 6).

## 2. Serialization

- UTF-8 JSON, one document, no byte order mark.
- Canonical form is RFC 8785 (JSON Canonicalization Scheme). A record's digest, where one is needed, is the SHA-256 of its canonical form.
- Duplicate object keys, `NaN`, `Infinity` and `-Infinity` are rejected. (The schema cannot see duplicate keys; the parser must.)
- Unknown fields are rejected everywhere (`additionalProperties: false`), as in the Sense contracts.
- Integers that can exceed 2^53-1 (timestamps, seeds) are decimal strings, see 3 and 5. Producers should also avoid such numbers inside `payload`.

## 3. Version and identity

- `record_version`: `MAJOR.MINOR.PATCH`. This schema file accepts `1.0.x` only.
- `record_id`: 1 to 128 characters from `A-Z a-z 0-9 . _ -`, starting alphanumeric. It identifies the record within the producer's namespace; global uniqueness is not claimed.
- `evidence`: required, the constant `SIMULATION_ONLY`. Nothing else, including an entry in `labels`, can stand in for it (DEP-004).

## 4. Time base

One time base per record: `{clock_domain, clock_id, unit}`.

- `unit` is always `ns`. Every `at` is a decimal string of an unsigned 64-bit integer: `0` to `18446744073709551615`, no sign, no leading zeros, no fraction.
- `clock_domain` is one of `MONOTONIC` (a real monotonic reading, as Motion's injected clock and Sense's monotonic option), `VIRTUAL_MONOTONIC` (a simulator-advanced virtual clock, as Community's `now_ns`) or `DECLARED_UTC` (a UTC reading, as Sense's utc option).
- `clock_id` names the clock instance. Two clocks are comparable only when both `clock_domain` and `clock_id` are equal and the producer says they share an origin. SIM never converts one domain to another and never compares across them. A mapping between clocks, if one is ever needed, must be an external, declared artifact and is outside this version.
- A record has exactly one time base, so mixing sources on incompatible clocks in one record is not expressible. Use separate records.

### Motion float milliseconds

Motion carries a finite, non-decreasing floating-point `now_ms`. To place such a value in a record:

1. The source is an IEEE-754 binary64 value. It must be finite. It is converted from the binary64 value itself, never from a display or JSON formatting of it.
2. Its decimal form is the number serialization that RFC 8785 section 3.2.2.3 defines (the ECMAScript `Number::toString` algorithm: the shortest digit string that round-trips to the same binary64), then expanded to plain decimal notation with no exponent. Language functions that implement this are only examples; the RFC procedure is the normative one.
3. Negative zero is treated as `0`. Any other negative value is rejected.
4. Multiply that decimal by 1,000,000 exactly, in decimal arithmetic.
5. The value converts only if the result is a whole number in `0 .. 18446744073709551615`. Otherwise the input is not representable and the record must not be produced. No rounding, truncation or clamping, ever.

Test cases: `0` -> `"0"`; `-0.0` -> `"0"`; `1.5` -> `"1500000"`; `0.1` -> `"100000"`; `1e-7` (0.1 ns) rejected; `-1` rejected; `18446744073709.55` -> `"18446744073709550000"` (accepted, below the bound); `18446744073709.56` -> rejected (its result, 18446744073709560000, is past 2^64-1); `NaN` and the infinities rejected. The original `now_ms` stays in `payload` unchanged. The rule is a subset: Motion traces that use sub-nanosecond milliseconds cannot be carried, and this is stated rather than hidden.

## 5. Seeds

`seeds` is a list of `{stream_id, algorithm, algorithm_version, seed?, effective_seed?}`. `stream_id` values are unique.

- `algorithm`: `SPLITMIX64` (Sense), `XORSHIFT64STAR` (Community) or `NONE` (Motion has no random stream). The algorithms are not interchangeable and no mapping between them is defined.
- `seed` is the supplied seed as a decimal uint64 string, stored exactly as given. It is required unless `algorithm` is `NONE`, and forbidden for `NONE`.
- `effective_seed` is optional metadata asserted by the producer for an algorithm-defined normalization (for example Community's seed 0 behaving as 1). Neither the schema nor SIM verifies that it is the correct normalization of `seed`. It never replaces `seed`, is only allowed with `seed`, and is omitted when no normalization occurs.
- `algorithm_version` is a non-empty string naming the exact definition in use. This draft does not enumerate versions; KOS-SIM-003 decides how they are pinned.

## 6. Inputs, outcomes and outputs

**Inputs** (`inputs`, ordered): `{id, sequence, at, source, kind, payload, outcome}`.

- `sequence` runs 1..n with no gaps. `at` is non-decreasing. `id` is unique across inputs.
- `source` and `kind` are lower-case identifiers (`[a-z][a-z0-9_.-]{0,63}`) naming the originating workstream and the operation. SIM does not define a closed list.
- `payload` is an inline JSON object. SIM does not interpret it.
- `at` is the time reading the input carried, expressed in the record time base. Motion's journal keeps that reading inside each call's own arguments, not in a separate field, and which argument holds it differs by method. SIM does not define that choice: the producer derives `at` from the call's time argument, and keeps the original argument in `payload`.

**Replay context** (`replay_context`, optional): `{source, kind, payload}`. Motion's `replay` builds a fresh engine from the backend description stored in the journal (`InputJournal.backend`) before applying any entry. That description is source-owned data. A producer that wants a Motion replay to be reconstructable carries it here, as an inline object, unchanged and uninterpreted by SIM. A record without `replay_context` carries the journal-entry semantics only and is not by itself sufficient to rebuild a Motion replay; this contract does not claim full Motion replay equivalence for it.
- `outcome.raised` is `null` when the input completed, or `{source, type}` when it raised. `type` is opaque, source-specific text. It has no meaning beyond its `source`, and exception class names are not universal.

**Replay.** Replay is defined by Motion's journal, not by SIM: apply the inputs in order to a fresh system; an input that raised when recorded must raise the same `type` again, and an input that did not raise must not. SIM defines no replay algorithm and no new comparison rule; a consumer that cannot reproduce an outcome reports a mismatch in its own terms.

**Outputs** (`outputs`, ordered): `{id, sequence, at, source, kind, payload | digest, caused_by?, compare?}`.

- Same `sequence`, `at`, `id`, `source`, `kind` rules as inputs.
- Exactly one of `payload` (inline object) or `digest` (`{algorithm: "sha256", value}`). A digest identifies the canonical (RFC 8785) form of the output value the producer would otherwise have inlined, or the raw bytes if the output is binary; the producer states which in `kind`.
- `caused_by` is an optional list of input `id`s that must exist. Sequence numbers alone do not establish causality.
- Outputs are observations. They take part in replay comparison only when `compare` is `true`; the default is `false`. Motion's journal compares no outputs, so `compare` is a SIM addition used only by consumers that choose to.

## 7. Artifact references and labels

`artifact_refs`: `[{role, relative_path, sha256, media_type}]`. `relative_path` is a forward-slash path relative to the record's own location, one or more non-empty segments separated by `/`. Each segment uses only ASCII letters, digits, `.`, `_` and `-`, and does not begin with `.`. That excludes absolute paths, empty segments (`a//b`), `.` and `..` segments, hidden names, backslashes, colons, percent-encoding, non-ASCII characters (so no Unicode normalization question) and URLs. The path is compared byte for byte; consumers must not case-fold or normalize it. `sha256` is the digest of the referenced file's raw bytes as stored. The record never embeds artifact bytes.

`labels` is a unique list of short free-form strings. They are never evidence and cannot override or replace `evidence`.

## 8. Rules the schema cannot express

A conforming consumer must also check, and the `invalid-rule` examples show each: input `sequence` and output `sequence` are 1..n without gaps; `at` is non-decreasing within each list; `id`s are unique within their list; every `caused_by` id names an input; `stream_id`s are unique; no duplicate JSON keys; a `NONE` seed stream carries no seed. Executable checks for these belong to KOS-SIM-004 (not yet approved when this contract was written; later accepted, kritva-program approval A915).

## 9. Compatibility

- Patch: a clarification or correction that does not change which records are accepted or what they mean.
- Minor: new optional fields or new enum values. A new minor is a new schema file.
- Major: incompatible changes.
- A consumer implements one schema version. It always rejects unknown fields and unknown enum values, and rejects any record whose major differs from, or whose minor is higher than, the version it implements, unless it explicitly supports that version. Strictness is not relaxed to get forward compatibility.
- Producers emit the lowest schema version that fully represents the record. This contract does not promise that a consumer of an older minor can read records written for a newer one, or the reverse for records that use later additions.
- Source fault codes are never remapped. Sense codes, Motion backend codes and Community errors travel inside `payload` or `outcome.raised` with their `source`; SIM defines no common fault vocabulary.

## 10. AC6: comparison with the inventoried Motion journal

Reference: KOS-SIM-001 inventory, section 2, and `stores/journal.py` of kritva-motion read directly while revising this contract: entries `{sequence, method, args, kwargs, raised}` where `raised` is the exception type name or none, 20 input methods, an `InputJournal.backend` backend description that `replay` hands to `engine_factory` before applying any entry, `replay` raising `ReplayMismatch` when raising behaviour differs, in-memory Python only, no serialization. The inventory did not list the `backend` field; this contract does, and it is the reason for `replay_context`.

| Motion journal | Record | Note |
|---|---|---|
| ordered entries, applied in order | `inputs`, ordered | same order semantics |
| `sequence` | `sequence` | 1..n |
| `method` (one of 20 `INPUT_METHODS`) | `kind` with `source: "motion"` | the method list stays Motion's; SIM does not enumerate it |
| `args`, `kwargs` | `payload` (`{"args": [...], "kwargs": {...}}`) | original values kept as JSON; Python objects that are not JSON are not portable and the producer must encode them |
| monotonic reading each input carried | `at` | converted by the section 4 rule; unrepresentable readings are rejected |
| `raised` (exception type or none) | `outcome.raised` (`null` or `{source, type}`) | the same-type-or-none comparison is Motion's, reused unchanged |
| `InputJournal.backend` (backend description the engine is built with) | `replay_context` (optional) | source-owned, carried unchanged; without it the record is not sufficient to rebuild a Motion replay |
| `ReplayMismatch` | none | consumer behaviour, not data |
| no durability, no serialization, reads no clock | portable JSON, no clock reads | this is the gap the record fills |

Where this table relies on the inventory rather than on the Motion source, it inherits the inventory's limits: KOS-SIM-001 read Motion at its pin but ran no tests. This contract introduces no replay semantics beyond the table. Points that are SIM additions and not Motion semantics are listed so reviewers can reject them: `compare`, `caused_by`, `id`, the time base object, and the artifact and seed sections.

## 11. Out of scope

No simulator, backend, physics engine or SDK adapter; no validator or fixtures runner (KOS-SIM-004); no baseline or weights (KOS-SIM-003 was not yet approved when this contract was written; it was later accepted, kritva-program approval A914, with its own [artifact interface contract](ARTIFACT_INTERFACE_CONTRACT.md)); no SW-DEMO mapping; no physical validation or safety claim.

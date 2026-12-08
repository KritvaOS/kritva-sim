# KOS-SIM-001 inventory: existing simulation assets and ownership boundaries

| Field | Value |
|---|---|
| Task | KOS-SIM-001 (`planning/TASKS.md` at kritva-sim `4df3a9c32dd60479aac37cc09900dfcce73f50d9`) |
| Status of this document | Evidence for review. KOS-SIM-001 stays PROPOSED until the owner accepts it. This document is not an acceptance, a baseline weight or credit. |
| Prepared | 2026-12-08, by Claude (Cowork session) for the Owner, from the pinned commits below |
| Reviewer | ChatGPT (advisory), against D-206 and the KOS-SIM-001 to KOS-SIM-004 criteria. Post-merge review of PR #2 on 2026-12-08 found the inventory substantively consistent with D-206 and asked for the wording changes made in this revision. ChatGPT could not fetch the repository files in that session, so the pinned hashes and source-level claims were not independently re-verified by it. |
| Scope | Evidence only. It records what exists. It makes no implementation commitment and does not widen KOS-SIM-001 into simulator work. Software and simulation only (DEP-004). |

## 1. Method and pins

Every statement below was read from the files at the commits in this table, exported with `git archive` from `origin/main` of each repository. The sha256 of each cited file is in Appendix A, so a reviewer can re-check any claim with `git show <commit>:<path>`.

| Repository | Immutable commit | Owning workstream |
|---|---|---|
| `KritvaOS/kritva-motion` | `5fd4d15c38e2b926325b7f972415c7eb851c5001` | MOTION |
| `KritvaOS/kritva-sense` | `44ab5e12d6f082fcc8858f4c7959fe8129f19a31` | SENSE |
| `KritvaOS/kritvaos-community` | `b07b0d7ce1320611c2073425783bed6009ce06c2` | COMMUNITY |
| `KritvaOS/kritva-sim` | `4df3a9c32dd60479aac37cc09900dfcce73f50d9` | SIM |

Limits of this inventory (stated so they are not mistaken for findings):

- No tests were run. The inventory is by reading source, documentation and task records.
- Community C++ headers sit too deep in the folder tree for the tooling used, so Community assets are described from their `.cpp` files, CMake files and task records. Header-only facts (class members, the exact `virtual_timestamp` formula) are marked "not inspected".
- `kritva_sense/conformance.py` (the consumer harness) was read through `CONFORMANCE.md` only. Frame graph and stream validators were read at module level, not line by line.
- Task and acceptance statuses are quoted from each repository's own records. This document does not confirm them against kritva-program.

## 2. Asset 1: Motion S1 contract simulator and its replay journal

**Owner:** MOTION. **Tasks:** KOS-MOTION-004 (backend interface, S1 simulator, driver, gates; ACCEPTED by the owner 2026-11-15, software evidence only, simulation only) and KOS-MOTION-005 (stores, configuration, event publisher; ACCEPTED 2026-11-15; contains the input journal). Source: `planning/TASKS.md`.

| Item | Evidence |
|---|---|
| Paths | `src/kritva_motion/backend/simulator.py` (class `Simulator`), `backend/interface.py` (port `ExecutionBackend`), `backend/capabilities.py`, `backend/reports.py`, `runtime/driver.py` (class `Driver`), `stores/journal.py` (`InputJournal`, `RecordingEngine`, `replay`) |
| Fidelity | Level S1, a scripted contract simulation. Contract 17.7 names three levels, S1 (contract simulation), S2 (joint dynamics) and S3 (robot kinematics and dynamics), and describes them as future implementation work; S1 has since been implemented by KOS-MOTION-004. S2 and S3 are not implemented in the pinned commit. The simulator models no joint dynamics and no kinematics (`simulator.py` module docstring). |
| Inputs | A plain-data script (`joints` with per-joint dispatch, termination, hold and feedback entries; `events` with health and fault entries) and an optional capability declaration. Both are validated at construction and an inconsistent one raises `ScriptError`. Time is the caller's monotonic reading `now_ms`, a finite number that must not go backwards (`ClockError`). |
| Outputs | Operation answers and `Report` records of the contract's own kinds (execution started, rejected, termination confirmed, hold confirmed, hold released, hold release failed, feedback, health, fault, fault cleared). Every output is marked `simulated` (contract 17.7). |
| Determinism | Same script and same calls give the same answers and reports byte for byte. No randomness, system clock, thread or I/O. An operation with no scripted answer is rejected `NOT_SCRIPTED`; a report that is not scripted is never produced. |
| Dependencies | Standard library only. The simulator imports `kritva_motion.backend` modules only. The port is the single way Motion reaches a backend (17.1). |
| Existing contracts | Motion contract section 17 (17.1 to 17.7), interpretations I-40 (declaration shape), I-41 and I-43 (driver, pull-based polling). |
| Tests | `tests/backend/test_simulator.py` (29 test functions); `tests/integration/loopback_backend.py` is a second, deliberately different conforming backend used for the swap test CT-BE-06, kept under `tests/` so the package ships one simulator; 13 golden regression traces under `tests/regression/golden/`, rendered by `tests/regression/golden_support.py`. |
| Limitations stated by the source | No joint dynamics, no kinematics, no physical meaning. A completed simulated move shows only that the driver reacted to scripted reports as the contract says. |

**Replay journal (the semantics KOS-SIM-002 is to reuse).** `stores/journal.py` records, in order, every input applied to the lifecycle engine, with the monotonic reading each carried. Each entry is `{sequence, method, args, kwargs, raised}`; there are 20 input methods (`INPUT_METHODS`). `replay(journal, engine_factory)` applies a journal to a fresh engine and raises `ReplayMismatch` if an input that raised when recorded does not raise the same type again, or the reverse. The source states plainly that it is an implementation aid, not a contract field and not a history field, that the journal is a Python list with no durability claim, and that it reads no clock. It has no serialization format: arguments are Python objects.

## 3. Asset 2: Sense synthetic data generator and frame graph / stream checks

**Owner:** SENSE. **Tasks:** KOS-SENSE-004 generator (ACCEPTED, D-086, milestone V2-M2-SENSE-001), KOS-SENSE-003 frame graph validation (ACCEPTED, D-085, V2-M5-SENSE-001), KOS-SENSE-005 stream contract and validator (ACCEPTED, D-088, V2-M7-SENSE-001), KOS-SENSE-006 consumer conformance harness (ACCEPTED, D-089, V2-M7-SENSE-001). Source: `planning/TASKS.md`.

| Item | Evidence |
|---|---|
| Paths | `src/kritva_sense/generator.py` and `GENERATOR.md`; `frame_graph.py`; `stream.py`; `validator.py`; `conformance.py` with `CONFORMANCE.md`; contracts under `contract/` (`SENSE_CONTRACT.md`, `FRAME_GRAPH_CONTRACT.md`, `STREAM_CONTRACT.md` and schemas) |
| What it is | Synthetic data and reference validators. `GENERATOR.md` section 1: "not a simulator", defines no contract, models no real sensor, noise, calibration or robot, makes no accuracy or safety claim. |
| Fidelity | Stated by the source: plausible in form only, not physically meaningful. No simulation level is claimed. |
| Inputs | A seed (integer 0 to 2^64 - 1), sensor kind (`imu`, `range`, `encoder`, `temperature`), sensor id, count (at most 1,000,000), start sequence, start time and step in ns (default 10,000,000), clock (`monotonic` or `utc`), frame, and requested faults by index. Frame graphs: seed, extra frames (0 to 100), optional defect. |
| Outputs | JSON documents with sorted keys: `samples` (contract 0.1.0 samples), `expectations` per requested fault (`index`, `fault`, `expected_code`), generator version and seed. Frame graphs with an expected defect code. Every generated item is checked with the reference validators before it is written. |
| Determinism | PRNG is SplitMix64 implemented in the module, not Python's `random`; integer arithmetic plus exactly rounded IEEE 754 operations only, no libm function. Known-answer values are stated for seeds 0 and 1234567. Tested on the CI platform only; no wider platform matrix is claimed. |
| Time | Timestamps are `{value, unit: ns, clock}` with the clock named `monotonic` or `utc`. |
| Fault model | Named sample faults (`stale`, `missing`, `invalid`, `regression`, `gap`, `boundary`, `bad_unit`, `unknown_frame`, `missing_measurement`, `bad_timestamp`, `bad_version`) and graph defects (`cycle`, `duplicate_edge`, `multiple_parents`, `not_unit_quaternion`), each with a stated expected code (or none where the contract treats it as conformant). |
| Dependencies | Standard library only. The generator checks itself against `validator.py` and `frame_graph.py`. |
| Existing contracts | Sense data contract 0.1.0, frame graph contract 0.1.0, stream contract 0.1.0 (record kinds open, sample, close, with sequence and timestamp rules). |
| Tests | `tests/generator/`, `tests/frame_graph/` (valid and invalid fixtures), `tests/stream/` (valid and invalid fixtures), `tests/conformance/`, `tests/regression/` with golden files. |
| Limitations stated by the source | Synthetic data only. No physical, noise or timing model; no real sensor driver; no transport, streaming or real-time behaviour; no integration with Mind, Motion or Skill. |

## 4. Asset 3: Community simulated transport and mock hardware

**Owner:** COMMUNITY. **Tasks:** KOS-I4 I4-003 "Deterministic Simulated Transport" (Done, software; architect PASS `c40fbb2`), KOS-I3 I3-005 "Mock Device / Endpoint implementation" (Done). The Community task records state that the human safety reviews C014 and C015 are closed and that reviewer independence is not stated in the ledger; software contract only. Source: `planning/milestones/KOS-I3/TASKS.md`, `KOS-I4/TASKS.md`.

| Item | Evidence |
|---|---|
| Paths | `hardware/transport/src/simulated_transport.cpp` (class `SimulatedTransport`, requirements TR-001 and TR-002); `hardware/remote/src/loopback_link.cpp` (`LoopbackLink`, the explicit same-process driver); `hardware/mock/src/mock_endpoint.cpp` (`Injection`), `mock_imu.cpp`, `mock_motor.cpp` (requirements DER-502, DER-701, DER-702, DER-802, DER-803); `hardware/mock/CMakeLists.txt`. Headers under `include/` not inspected. |
| Fidelity | No fidelity level is stated in the files inspected. The simulation instructions below require one to be documented; it may be in the headers, which were not inspected. From the sources read: a functional model with virtual-time latency, loss, duplication and reordering. Nothing read claims cycle or hardware accuracy. |
| Inputs, transport | Per direction (`NEXUS_TO_EDGE`, `EDGE_TO_NEXUS`): `queue_capacity` 1 to 65536, `latency_ns`, `drop_permille`, `duplicate_permille`, `reorder_permille` (each 0 to 1000), `reorder_delay_ns`, `seed`, and scripted per-send-index faults (`drop`, `duplicate`, `extra_delay_ns`, `duplicate_extra_delay_ns`). Frames are 1 to 65536 bytes. |
| Time | A virtual clock `now_ns` (unsigned 64-bit) moved only by `advance(dt_ns)` (overflow is refused) or `step()`. Not host wall-clock time. `LoopbackLink::advance` steps the clock in quanta and pumps both ends after each. |
| Determinism | xorshift64* with a fixed portable generator; seed 0 is treated as 1. Exactly three random draws per accepted send so one decision never shifts another. Statistics are kept per direction (sent, dropped, duplicated, delivered, rejected, discarded on disconnect). |
| Inputs, mock hardware | Settings read from a `Configuration`: `start` and `step` integers for the IMU sequence, `min_rad_s` and `max_rad_s` for the motor, and injection settings `fail_after_<unit>` and `fault_after_<unit>` (0 to 1,000,000), plus a `fail_next` flag. |
| Outputs, mock hardware | `MockAccelerationEndpoint` and `MockAngularVelocityEndpoint` produce a deterministic arithmetic sequence (acceleration is `{x, -x, 9.81}` with `x = start + step * (n - 1)`), a produced counter and a `virtual_timestamp`. `MockMotorCommandEndpoint` validates a velocity command against limits before acting and sets a model velocity; a fault, stop or shutdown commands it to zero. `MockPositionEndpoint` is constructed with the same motor model and command endpoint; its read behaviour was not inspected. |
| Dependencies | The hardware abstraction only (`kritva::hardware`); no driver, bus or transport (`hardware/mock/CMakeLists.txt`). C++20. |
| Existing rules | `.github/instructions/simulation.instructions.md` (applies to `sim/**`, `tests/**`, `tools/**`) requires: document the fidelity level; preserve the real contracts and avoid simulation-only APIs; keep time semantics explicit and distinguish simulated, logical and host time; record seed, model version and configuration for reproducibility; give fault injection an explicit expected behaviour; never invent hardware timing, register semantics or simulator capabilities. |
| Review ownership | `ownership.md` lists `sim/` under `kritva-verification` with `kritva-code-reviewer`. |
| Tests | `tests/hardware/unit/simulated_transport_test.cpp`, `loopback_link_test.cpp`, `mock_test.cpp`; `tests/hardware/integration/mock_runtime_integration_test.cpp`, `edge_transport_test.cpp`, `frame_transport_test.cpp`; `tests/hardware/sanity/mock_sanity.cpp`. |
| Limitations | No dynamics or physical model in the mock motor. Mock acceleration is an arithmetic sequence, not a sensor model. |

**Submodule state.** Community `.gitmodules` registers `sim` at `KritvaOS/kritva-sim` (source commit `4df3a9c`, per the Community V2-M1 alignment audit). The same audit states that all six sibling submodules are registered, not integrated: no source, build or runtime link is claimed.

## 5. Ownership and reuse boundaries

| Asset | Stays owned by | SIM may | SIM may not |
|---|---|---|---|
| Motion S1 simulator, port, driver | MOTION | Reference its contract (section 17), vocabulary and report kinds; inventory it. Any later use through an SDK adapter (KOS-SDK-006) is future and conditional on an approved SIM interface; no such adapter is claimed to exist. | Reimplement it, imply that SIM owns its implementation, redefine Motion semantics, or take over ownership of the backend port (17.1). |
| Motion input journal | MOTION (in-memory journal and lifecycle input semantics) | Reuse its semantics: ordered inputs with the monotonic reading, deterministic replay, and "raised the same type" mismatch rule. SIM defines its own portable serialization and record representation. | Treat the Python journal as a portable format, depend on Motion's internal input-method list, or invent a parallel journal semantics (KOS-SIM-002 AC6). |
| Sense generator, validators, stream contract | SENSE | Reference its seeds, expectations and contract codes and preserve their provenance. | Alter the Sense contracts, present synthetic data as a sensor model, or treat Sense codes as SIM-wide fault codes (any mapping is for KOS-SIM-002 and KOS-SIM-003). |
| Community simulated transport, mock hardware | COMMUNITY | Reference its link model and fault vocabulary, only to the extent inspected (headers were not inspected); inventory it. | Reimplement it, or assume its headers or behaviour beyond what its own contract states. |
| Scenario/replay record, artifact interface, manifest, contract conformance suite | SIM (D-206) | Define and own these (KOS-SIM-002 to KOS-SIM-004). | Select a physics engine or simulator backend (explicit exclusion). |

SIM owns the cross-workstream portable contract, not the underlying Motion, Sense or Community implementations. This inventory does not normalize the three timebases, the two PRNGs or the fault vocabularies in section 6: those are design decisions for KOS-SIM-002 and KOS-SIM-003, not facts established here.

## 6. Duplicate scope and unresolved integration questions

These are observations for later tasks. None is a commitment.

1. **Three timebases.** Motion: a finite number `now_ms` of milliseconds on an injected monotonic clock. Sense: an integer in ns with a named clock (`monotonic` or `utc`). Community: an unsigned 64-bit virtual `now_ns`. No conversion or shared rule exists. KOS-SIM-002 must define the record's timebase explicitly, with clock domain and unit; a numeric conversion alone would not establish equivalent time semantics.
2. **Two PRNGs, one without.** Sense uses SplitMix64 with a seed from 0 to 2^64 - 1. Community uses xorshift64* where seed 0 equals seed 1. Motion uses no randomness. A bare "seed" field is ambiguous; the record needs the generator algorithm and version as well.
3. **Journal is not portable.** Motion's journal has no serialization, holds Python objects, and lists engine-specific input methods. Only its semantics can be reused.
4. **No common "simulation-only" label.** Motion marks every output `simulated`. Sense says synthetic. Community mocks are named mock. KOS-SIM-002 and KOS-SIM-003 must map each onto the mandatory simulation-only evidence label (DEP-004).
5. **No shared fault vocabulary.** Sense expected codes (contract codes and `FG_`/`STREAM_` codes), Motion backend fault codes (`BACKEND_UNAVAILABLE`, `BACKEND_COMMUNICATION_LOSS`, `BACKEND_EXECUTION_FAILURE`), and Community injection settings and error codes are separate.
6. **Possible duplicate scope.** The Sense generator and the Community mock IMU both produce deterministic IMU-like data in different forms (seeded values against an arithmetic sequence with a fixed 9.81). Which is reference data for a scenario is undecided.
7. **Fidelity ceiling.** Contract 17.7 leaves S2 and S3 as future work; no asset here is above S1 or functional level.
8. **No SIM architecture document at the pinned commit.** At `4df3a9c` the kritva-sim repository holds `LICENSE`, `README.md` and `planning/TASKS.md`. KOS-SIM-001 acceptance criterion 5 requires the inventory to be linked from "SIM architecture documentation". The advisory review recommended a minimal `ARCHITECTURE.md` (purpose, D-206 boundary, links, exclusions); this revision adds it. Criterion 5 stays pending until the document is reviewed and the Owner accepts.
9. **Related asset not in the task's list.** The Community Sense-to-Motion harness (D-201, D-203, DEP-009) exists as a separate V2-M5 planning item and is software and simulation evidence. It was not inspected at the pinned commit. The advisory review recommended keeping it out of KOS-SIM-001 and tracking it as a known related dependency, to be inventoried under its own scope. Owner confirmation is pending.
10. **Not integrated.** Community's `sim` submodule is registered, not integrated; the Community CI build fetches only core (Community AGENTS.md section 23).

## 7. Acceptance criteria cross-check (KOS-SIM-001)

| Criterion | State |
|---|---|
| 1. Each asset identified by repository, immutable commit or tag, path and owning workstream | Met for the three listed assets: sections 1 to 4, Appendix A. |
| 2. Capabilities, inputs, outputs, dependencies, limitations and existing contracts recorded | Met at the depth described in section 1; header-only Community facts are marked not inspected. |
| 3. Existing ownership distinguished from SIM-owned responsibilities | Met: section 5. |
| 4. Duplicate scope and unresolved integration questions listed | Met: section 6. |
| 5. Reviewed and linked from the SIM architecture documentation | Pending. `ARCHITECTURE.md` now links this inventory; acceptance of the review and the criterion is the Owner's. |

## Appendix A: evidence files and their sha256

Each path is relative to the repository named in its group and is at the pinned commit in section 1.


**kritva-motion**

| Path | sha256 |
|---|---|
| `src/kritva_motion/backend/simulator.py` | `c8252971861514d550372e5db6093c3c804b1256c3101cc553eb58134cbdc123` |
| `src/kritva_motion/backend/interface.py` | `a178f05240d7246baba8a293fa089ef4b8a9f7d84ad38b010337278131a18f0c` |
| `src/kritva_motion/backend/capabilities.py` | `c43331a6727c36f2fc5682a8d230f01850b9c23862565e2dcd6286a0a22a42f0` |
| `src/kritva_motion/backend/reports.py` | `7413e1d5638db971b87d53714ab438be59ea4dba48573f3e53dae431dfe285c8` |
| `src/kritva_motion/runtime/driver.py` | `d458503cf3738d2badf34131831f72a957c2da6ce7f588d2eb3c06ad70f64039` |
| `src/kritva_motion/stores/journal.py` | `05a58b52677cee615d17d6d5f7c6246add65327aca4eaf5ad8593d51af5be917` |
| `contract/MOTION_CONTRACT.md` | `dbd2d186f40b627726194290e22740aedef7486300eca116def0711ccb3a0d3e` |
| `planning/TASKS.md` | `50ee9ae31288e39405f8edede117cf556d335c6eaa76f9461fff0236832e774b` |
| `tests/backend/test_simulator.py` | `c63cb9426d14cc9ce629f5be848c9f87376c531cf3f649fd9bc6274665aa417c` |
| `tests/integration/loopback_backend.py` | `d333709aadb1abc8a22bea57ae6a2d3a2373cc47a018f6409153e00ddc217538` |
| `tests/regression/golden_support.py` | `60b575b182289b777b157cc094d65603636a0a6a16d94f9d681950ed8af08348` |

**kritva-sense**

| Path | sha256 |
|---|---|
| `src/kritva_sense/generator.py` | `e2ad1a243b1c029739774a663a8d3927f413f310a35620355578800adec4a7e8` |
| `src/kritva_sense/GENERATOR.md` | `ef90279f132666dfd71ca3bda312ea4dac2201f6a78c988d10a2f198b645701f` |
| `src/kritva_sense/frame_graph.py` | `b955a656ba256c372a849c0e0512aac065b7bda66ab04cae8b0e462e0b7720ef` |
| `src/kritva_sense/stream.py` | `7e66e66f6fb0ca7633cdcc118531baf91bc6c16829a419dea02a0302637ae6cd` |
| `src/kritva_sense/validator.py` | `cc758f474c21d1963ebbc3c8629a2f59584ce7f463935064f46e5b98061ccaa6` |
| `src/kritva_sense/CONFORMANCE.md` | `5fc42704474db23ecf844c6c2ae271cb290ae81027d6a12eadbabf5d47e620e5` |
| `contract/STREAM_CONTRACT.md` | `ac6aafea196224509a673c6f4e71c6a983575a24b816cb794669b17e1ff62bf4` |
| `planning/TASKS.md` | `34b6c5ec91345199e47cbfaca4927e93f8fa4ffd2408f5ba419ae284a9afe737` |

**kritvaos-community**

| Path | sha256 |
|---|---|
| `hardware/transport/src/simulated_transport.cpp` | `f9b4e51df4e70dd3b12388a6905c10d9646084763b38f760d3f4356335503766` |
| `hardware/remote/src/loopback_link.cpp` | `ed723472524b3f8ea56947a44c465bba675945446439e7d0276adf665352f062` |
| `hardware/mock/src/mock_endpoint.cpp` | `ce4e10adbf8244dedbd1e7088a78286b9553d3198ba3807e0a14f25a56e46157` |
| `hardware/mock/src/mock_imu.cpp` | `421fb4adb4b6538449c9dac4eb69f3630d8966f10065453b285dfee5454476c3` |
| `hardware/mock/src/mock_motor.cpp` | `ee749161863bbd60d3ea0a07d124e2bbe645d3f3ac1e28743bd004e114ed5d2e` |
| `hardware/mock/CMakeLists.txt` | `600cd5e026901fdf0b00c786cbb5988d285a02fe94040a0cbdfd7476b3329485` |
| `.github/instructions/simulation.instructions.md` | `358d7f4f5aac3caf8a8b0a394938185aab848eb082e1709a1ce72defa0c93c5d` |
| `ownership.md` | `2f2618dd9a7e28fedb70eb68d527df9ce30d98eed6c399031cac69edb0101b87` |
| `planning/milestones/KOS-I3/TASKS.md` | `af5e33c4571ee604322c303035009f669f6623f85120982546bdf8888e430a23` |
| `planning/milestones/KOS-I4/TASKS.md` | `bcc0c1846fcff956385d01d111c7768b0331b3b3024b4bd98153b0a961b571ad` |
| `planning/audits/COMMUNITY_V2_M1_ALIGNMENT_AUDIT_v1.0.md` | `cec6a0a450beb8fb37d9f4b1c7e07311d8e7227dbc59065fa398eb9d314c32f1` |

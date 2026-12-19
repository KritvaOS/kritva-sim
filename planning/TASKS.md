# SIM Task Register

**Repository:** `KritvaOS/kritva-sim`  
**Workstream:** `SIM`  
**Planning status:** KOS-SIM-001 to KOS-SIM-004 are in the frozen program baseline (v20) and accepted by the owner; kritva-program credits them (approvals A912 to A915)  
**Initial allocation:** V2-M2  
**Scope:** Simulation artifact contracts and conformance only. This register does not select or implement a simulation backend.

## Governance and accounting

- The SIM workstream owns the canonical simulation artifact interface and portable scenario/replay contract (program decision D-206).
- This repository does not replace the Motion S1 simulator, Sense generator/frame-graph checks, or Community simulated transport/mock hardware.
- The initial four tasks have a proposed planning estimate of **18 points** (range **14–22**). These estimates are not baseline weights, accepted progress, or credit. They require the program's normal baseline proposal and owner freeze procedure.
- All work and evidence under this initial scope are software/simulation-only. They are not physical or safety validation (DEP-004).
- V2-M5 demo mapping for SW-DEMO-07 is separate and is not created by this register. V2-M6 remains HOLD.

## Tasks

| Task ID | Title | Target milestone | Proposed estimate | Range | Planning status |
|---|---|---|---:|---:|---|
| KOS-SIM-001 | Inventory existing simulation assets and define ownership boundaries | V2-M2 | 3 | 2–4 | ACCEPTED (owner accepted 2026-12-08; recorded in kritva-program D-214) |
| KOS-SIM-002 | Define portable scenario and replay record contract | V2-M2 | 5 | 4–6 | ACCEPTED (owner accepted 2026-12-08; recorded in kritva-program D-215) |
| KOS-SIM-003 | Define simulation artifact interface, manifest and versioning | V2-M2 | 5 | 4–6 | ACCEPTED (owner accepted 2026-12-09; recorded in kritva-program DECISIONS.md) |
| KOS-SIM-004 | Develop contract conformance suite and reference fixtures | V2-M2 | 5 | 4–6 | ACCEPTED (owner accepted 2026-12-09; recorded in kritva-program DECISIONS.md) |
| **Total** | | | **18** | **14–22** | |

## KOS-SIM-001 — Inventory existing simulation assets and define ownership boundaries

**Objective:** Establish an evidence-backed inventory before drafting a new interface.

**Required inventory:**
- Motion S1 simulator, including its current contract and execution boundaries.
- Sense data generator and frame-graph validation assets.
- Community simulated transport and mock hardware.

**Acceptance criteria:**
1. Each asset is identified by repository, immutable commit or tag, path, and owning workstream.
2. Capabilities, inputs, outputs, dependencies, limitations, and existing contracts are recorded.
3. Existing ownership is distinguished from SIM-owned contract/interface responsibilities.
4. Duplicate implementation scope and unresolved integration questions are explicitly listed.
5. The inventory is reviewed and linked from the SIM architecture documentation.

## KOS-SIM-002 — Define portable scenario and replay record contract

**Objective:** Define one portable scenario/replay record, reusing the semantics of the Motion input journal (`KOS-MOTION-005`).

**Required fields:** timebase, seeds, inputs, outputs, contract version, artifact references, and evidence labels.

**Acceptance criteria:**
1. A versioned schema defines required fields, types, constraints, and compatibility expectations.
2. Timebase and seed semantics are deterministic and unambiguous.
3. Inputs and outputs have stable references and defined serialization rules.
4. The record carries explicit version information and the mandatory simulation-only evidence label.
5. Valid and invalid examples are provided.
6. The contract is checked against the inventoried Motion journal semantics; no parallel journal semantics are invented.

## KOS-SIM-003 — Define simulation artifact interface, manifest and versioning

**Objective:** Define the canonical interface and manifest for simulation artifacts produced or consumed by compatible tools.

**Acceptance criteria:**
1. Producer and consumer responsibilities and the artifact lifecycle are specified.
2. Artifact identity, metadata, manifest fields, and integrity references are defined.
3. Contract/schema versioning and compatibility rules are explicit.
4. References to scenario/replay records are unambiguous and portable.
5. Simulation-only evidence classification is mandatory and cannot be confused with physical or safety evidence.
6. The interface does not select a physics engine, simulator backend, or runtime implementation.
7. The interface is documented with valid and invalid examples.

## KOS-SIM-004 — Develop contract conformance suite and reference fixtures

**Objective:** Provide executable checks for the SIM-owned contracts.

**Acceptance criteria:**
1. Schema and manifest validation cover valid and invalid fixtures.
2. Required-field, type, version, compatibility, and integrity-reference failures are tested.
3. Replay record validation covers timebase, seeds, inputs, outputs, and version metadata.
4. The simulation-only evidence label is required and validated.
5. Tests are deterministic and runnable through a documented local command.
6. A conformance report identifies contract version, fixture set, and pass/fail results.
7. The suite validates contracts only; it does not claim simulator-backend or physical-hardware conformance.

## Dependencies and non-duplication

| Dependency | SIM relationship |
|---|---|
| D-206 / DEP-008 | Establishes SIM ownership of the artifact interface and replay contract |
| KOS-MOTION-005 | Source semantics for the portable replay record |
| V2-M2-MOTION-004 | Existing S1 simulator; inventory and reference only |
| Sense generator/frame-graph checks | Existing asset; inventory and reference only |
| Community simulated transport/mock hardware | Existing asset; inventory and reference only |
| KOS-SDK-006 / V2-M5-SDK-001 | SDK adapter consumes the approved SIM interface; no duplicate adapter ownership |
| V2-M5-SENSE-001 / MOTION-001 / MIND-001 / SKILL-001 | Later consumers/validation; no tasks duplicated here |

## Explicit exclusions

- Selecting or implementing Gazebo, MuJoCo, Renode, or another simulation backend.
- Building a new physics engine or simulator runtime.
- Reimplementing Motion S1, Sense generation, or Community mock transport.
- SDK adapter implementation.
- SW-DEMO-07 mapping or readiness claims.
- Physical robot, actuator, or safety validation.

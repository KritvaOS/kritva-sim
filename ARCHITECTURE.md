# kritva-sim architecture

| Field | Value |
|---|---|
| Status | Minimal architecture statement for planning. Not an interface design. |
| Governing decisions | D-206 (placement, interface owner, shared replay contract), D-208 (registration of this repository and its V2-M2 planning scope) |
| Software and simulation only | Nothing in this repository is physical or safety validation (DEP-004). |

## Purpose

kritva-sim holds the public simulation artifact interface and its conformance, and one portable scenario and replay record, mirroring the Control Plane API pattern (D-162). It is the SIM workstream's repository (D-206).

## Ownership boundary

SIM owns the cross-workstream portable contracts and their conformance. It does not own, and does not reimplement, the existing simulation assets of other workstreams: the Motion S1 simulator and input journal, the Sense generator and frame-graph checks, and the Community simulated transport and mock hardware. Those assets keep their owners; the inventory records them.

## Scope exclusions

- Selecting or implementing a simulator backend or physics engine.
- Reimplementing Motion S1, Sense generation or Community mock transport.
- SDK adapter implementation.
- SW-DEMO-07 mapping or readiness claims.
- Physical robot, actuator or safety validation.

## Documents

- [Task register](planning/TASKS.md): KOS-SIM-001 to KOS-SIM-004, all PROPOSED.
- [KOS-SIM-001 inventory](planning/KOS-SIM-001/INVENTORY.md): evidence of the existing simulation assets, pinned to immutable commits.

KOS-SIM-001 is not accepted. The planning estimate in the task register is not a baseline weight.

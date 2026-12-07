# Kritva Sim

**Kritva Sim** is the canonical home for Kritva's simulation artifact contracts and conformance suite.

## Initial scope

The first registered scope is V2-M2 contract foundation:

1. Inventory existing simulation assets and ownership boundaries.
2. Define a portable scenario/replay record, reusing Motion input-journal semantics.
3. Define the simulation artifact interface, manifest, and versioning rules.
4. Implement contract conformance checks and reference fixtures.

This repository owns the simulation artifact interface and portable scenario/replay contract under program decision D-206. It does not initially implement or select a simulator backend.

## Existing assets

The initial work inventories and reuses, rather than replaces:

- The Motion S1 simulator.
- Sense data generation and frame-graph validation.
- Community simulated transport and mock hardware.

## Governance

See [the SIM task register](planning/TASKS.md) for task scope, acceptance criteria, dependencies, exclusions, and planning estimates.

The initial estimate is 18 points (range 14–22). It is a planning estimate only: it is not a frozen program baseline, accepted progress, or credit. Baseline admission follows the normal owner-approved Kritva program procedure.

All initial work is software/simulation-only. It is not physical or safety validation (DEP-004). V2-M5 demo mapping is separate; V2-M6 remains HOLD.

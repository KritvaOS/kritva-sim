# Kritva Sim

> The canonical home for Kritva's simulation artifact contracts and their conformance suite.

| Property | Value |
|---|---|
| Project | KritvaOS |
| Repository | `KritvaOS/kritva-sim` |
| Repository Type | Capability (contracts and conformance suite only; no simulator, backend or hardware) |
| Visibility Class | PUBLIC (program decision D-206 in kritva-program places the simulation artifact interface in "a new public repository") |
| GitHub Setting | PUBLIC (verified 2026-12-15 through the GitHub API) |
| Lifecycle Status | ACTIVE (software and simulation scope only; nothing is released, see section 14) |
| Repository Owner | Project owner (role; see section 15) |
| Architecture | [ARCHITECTURE.md](ARCHITECTURE.md) (minimal architecture statement for planning, not an interface design) |
| Milestones | No milestone document in this repository; the task allocation is in [planning/TASKS.md](planning/TASKS.md) and the derived program view in [status/STATUS.md](status/STATUS.md) (see section 8) |
| Tasks | [planning/TASKS.md](planning/TASKS.md) |
| Acceptance Criteria | Per task, in [planning/TASKS.md](planning/TASKS.md); evidence records under [planning/](planning/) |
| Status Reporting | [status/README.md](status/README.md): [status/status.json](status/status.json) (schema 2.0) and the generated progress view [status/STATUS.md](status/STATUS.md) (see section 10) |
| License | [LICENSE](LICENSE) (Apache License 2.0) |

## 1. Purpose and Scope

This repository owns the simulation artifact interface and the portable scenario and replay contract under program decision D-206, and the executable conformance checks for both. It does not implement or select a simulator backend.

The first registered scope is V2-M2 contract foundation:

1. Inventory existing simulation assets and ownership boundaries.
2. Define a portable scenario/replay record, reusing Motion input-journal semantics.
3. Define the simulation artifact interface, manifest, and versioning rules.
4. Implement contract conformance checks and reference fixtures.

Out of scope (see [ARCHITECTURE.md](ARCHITECTURE.md) and [planning/TASKS.md](planning/TASKS.md)): selecting or implementing a simulator backend or physics engine, reimplementing the Motion S1 simulator, Sense generation or Community mock transport, SDK adapter implementation, SW-DEMO-07 mapping or readiness claims, and physical robot, actuator or safety validation.

Record exporter (Owner decision of 2026-12-22, audit finding KCI-SIM-07): "Keep Sim responsible for contracts/conformance and Community for the exporter." kritva-sim holds the contracts and the conformance suite only. The scenario record exporter that the simulated slice needs belongs to [kritvaos-community](https://github.com/KritvaOS/kritvaos-community); the records it produces must satisfy the contracts under [contract/](contract/) and the rules the conformance suite checks. kritva-sim adds no runtime code for it. No exporter exists yet; how its records are run through the suite (today the suite checks the fixtures in this repository) is not defined yet. This records ownership only.

## 2. Position in the KritvaOS Ecosystem

Kritva Sim is the SIM workstream's repository. It defines contracts that simulation producers and consumers in other repositories can share. The work inventories and reuses, rather than replaces:

- The Motion S1 simulator.
- Sense data generation and frame-graph validation.
- Community simulated transport and mock hardware.

Those assets keep their owners; the inventory ([planning/KOS-SIM-001/INVENTORY.md](planning/KOS-SIM-001/INVENTORY.md)) records them. Plan, baseline and program status live in [kritva-program](https://github.com/KritvaOS/kritva-program).

## 3. Architecture

[ARCHITECTURE.md](ARCHITECTURE.md) states the purpose, the ownership boundary and the scope exclusions. Its status is "minimal architecture statement for planning, not an interface design". The interface detail is in the two contracts under [contract/](contract/); the conformance suite is described in [conformance/README.md](conformance/README.md).

## 4. Documents to Read First

| Document | Label, status | What it answers |
|---|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | AUTHORITATIVE for scope and ownership boundary; minimal planning statement | What SIM owns and does not own |
| [planning/TASKS.md](planning/TASKS.md) | AUTHORITATIVE for the SIM task register | Task scope, acceptance criteria, dependencies, exclusions and planning estimates |
| [contract/SCENARIO_RECORD_CONTRACT.md](contract/SCENARIO_RECORD_CONTRACT.md) | AUTHORITATIVE for the scenario and replay record; version 1.0.x, DRAFT per its heading | The portable record format |
| [contract/ARTIFACT_INTERFACE_CONTRACT.md](contract/ARTIFACT_INTERFACE_CONTRACT.md) | AUTHORITATIVE for the artifact manifest and interface; version 1.0.x, DRAFT per its heading | Artifact identity, manifest, integrity and versioning |
| [conformance/README.md](conformance/README.md) | REFERENCE | What the conformance suite checks and how to run it |
| [status/README.md](status/README.md) | REFERENCE | How this repository reports to the program |

## 5. Repository Structure and File Responsibilities

| Path | Responsibility | Label, status | Edit by hand? |
|---|---|---|---|
| [contract/](contract/) | The two contracts and their JSON Schemas | AUTHORITATIVE, DRAFT (version 1.0.x) | yes, under the contracts' versioning rules |
| [examples/](examples/) | Valid and invalid reference fixtures for both contracts | INPUT (read by the suite) | yes, with a matching entry in `conformance/expected.json` |
| [conformance/](conformance/) | Conformance suite (Python), its expectations, pinned requirements and unit tests | MIXED: code and tests; `expected.json` is INPUT | yes |
| [planning/](planning/) | Task register and per-task evidence records | MIXED: `TASKS.md` AUTHORITATIVE; `KOS-SIM-*/` EVIDENCE | `TASKS.md` yes; evidence append only |
| [status/](status/) | Program status report and derived snapshot | MIXED: `status.json` INPUT; `program_snapshot.json` SNAPSHOT; `STATUS.md` GENERATED | `status.json` yes; the others no |
| [scripts/progress_report.py](scripts/progress_report.py) | Renders or checks `status/STATUS.md` from the snapshot | Tool | yes |
| [scripts/check_readme.py](scripts/check_readme.py), [scripts/security/](scripts/security/) | README checker and commit-message checker, copied from the other Kritva repositories | Tool | yes |
| [tests/](tests/) | Unit tests for the README and commit-message checkers | Tool | yes |
| [SECURITY.md](SECURITY.md) | Security policy and reporting route (section 13) | AUTHORITATIVE | yes |
| [Makefile](Makefile) | `conformance` target | Tool | yes |
| [.github/workflows/](.github/workflows/) | CI workflows (section 11) | Tool | yes |

## 6. Toolchain, Getting Started and Development Workflow

| Tool | Purpose | Version | Check |
|---|---|---|---|
| Python | Conformance suite and status script | 3.11 or later (the pinned rpds-py needs 3.11; CI uses 3.12.16) | `python3 --version` |
| jsonschema and its dependencies | JSON Schema checks in the suite | pinned in [conformance/requirements.txt](conformance/requirements.txt) | `python3 -m unittest discover -s conformance/tests -t .` |
| make | Optional shortcut for the suite | any | `make conformance` |

Getting started: install the pinned packages once, preferably into a virtual environment, then run the suite. `make conformance` does not install anything; it expects the packages to be installed already.

Warning: the install command changes the active Python environment and downloads packages from the package index.

```
pip install -r conformance/requirements.txt
make conformance
```

| Command | Effect | Needs | Preview |
|---|---|---|---|
| `pip install -r conformance/requirements.txt` | modify (installs packages into the active Python environment) | network access to the package index | none |
| `make conformance` | check (runs the unit tests, then the conformance report, with `python`) | the pinned packages installed | none |
| `python3 -m unittest discover -s conformance/tests -t .` | check | the pinned packages installed | none |
| `python3 -m conformance` | check (prints the report as JSON; `--out FILE` also writes it to a file) | the pinned packages installed | none |
| `python3 scripts/progress_report.py --check` | check | standard library only | none |
| `python3 scripts/progress_report.py --write` | generate (rewrites `status/STATUS.md` from the snapshot) | standard library only | `--check` |

## 7. Dependencies and Interfaces

| Dependency | Direction | Kind | Contract | State |
|---|---|---|---|---|
| kritva-motion (input journal, KOS-MOTION-005; S1 simulator) | upstream | semantic reference | [contract/SCENARIO_RECORD_CONTRACT.md](contract/SCENARIO_RECORD_CONTRACT.md) | ESTABLISHED (reused semantics; inventoried, not a build dependency) |
| kritva-sense (generator and frame-graph checks) | upstream | reference | [planning/KOS-SIM-001/INVENTORY.md](planning/KOS-SIM-001/INVENTORY.md) | ESTABLISHED (inventory and reference only) |
| kritvaos-community (simulated transport and mock hardware) | upstream | reference | [planning/KOS-SIM-001/INVENTORY.md](planning/KOS-SIM-001/INVENTORY.md) | ESTABLISHED (inventory and reference only) |
| kritva-program | upstream | governance (decisions, baseline, status snapshot) | [status/README.md](status/README.md) | ESTABLISHED |
| jsonschema and its dependencies | upstream | test tooling | [conformance/requirements.txt](conformance/requirements.txt) | ESTABLISHED (pinned) |
| kritva-sdk adapter (KOS-SDK-006) and later consumers | downstream | runtime consumer of the contracts | [planning/TASKS.md](planning/TASKS.md) | PLANNED |
| kritvaos-community (scenario record exporter for the simulated slice) | downstream | producer of scenario records under the contracts; owned by Community (Owner decision 2026-12-22) | [contract/SCENARIO_RECORD_CONTRACT.md](contract/SCENARIO_RECORD_CONTRACT.md) | PLANNED (ownership recorded; no exporter exists) |

## 8. Roadmap

| Item | Document | Status and meaning of dates |
|---|---|---|
| Task allocation | [planning/TASKS.md](planning/TASKS.md) | Tasks allocated to V2-M2; see the register for each task's status |
| Program milestones | [status/STATUS.md](status/STATUS.md) | Derived snapshot of the kritva-program view; it can lag the program, and milestone dates are planning dates, not delivery commitments |

## 9. Tasks and Acceptance Criteria

Tasks and their acceptance criteria are in [planning/TASKS.md](planning/TASKS.md); the evidence for each task is under `planning/KOS-SIM-*/`. A task ID is registered by a kritva-program decision. Work is not accepted because code, a commit, a merged pull request or a local test exists: acceptance is an owner decision recorded in kritva-program. Planning estimates in the register are estimates, not credit.

## 10. Status Reporting and Program Integration

[status/README.md](status/README.md) explains the reporting. In short: `status/status.json` (schema 2.0) is this repository's hand-maintained task report; `status/program_snapshot.json` is a copied snapshot from kritva-program, and `status/STATUS.md` is generated from it by `scripts/progress_report.py`.

Four things stay apart. Execution is what this repository reports in `status.json`. Evidence is the commit, the CI run and its scope named there. Acceptance is decided by the owner in kritva-program, not by this repository's report. Release readiness is not claimed (section 14). The generated view is a derived snapshot that can lag its inputs. This repository sends facts only and claims no approval or credit.

## 11. Build, Test, Regression and Validation

| Check | Command | Effect | Runs in CI? | Expected |
|---|---|---|---|---|
| Conformance unit tests | `python3 -m unittest discover -s conformance/tests -t .` | check | yes (`conformance` workflow) | all tests pass |
| Conformance report | `python3 -m conformance` | check | yes (`conformance` workflow) | exit 0, `summary.failed` is 0 |
| Progress view matches snapshot | `python3 scripts/progress_report.py --check` | check | yes (`progress-check` workflow) | PASS |
| README structure | `python3 scripts/check_readme.py README.md` | check | yes (`readme-check` workflow) | PASS |
| README checker unit tests | `python3 -m unittest discover -s tests/readme_check -v` | check | yes (`readme-check` workflow) | all tests pass |
| Commit-message checker unit tests | `python3 -m unittest discover -s tests/commit_message_check -v` | check | yes (`commit-message-check` workflow) | all tests pass |

CI workflows:

- `conformance` ([.github/workflows/conformance.yml](.github/workflows/conformance.yml)): on pull requests and pushes to `main` that touch `contract/`, `examples/`, `conformance/` or the workflow file, and on manual dispatch. It installs `conformance/requirements.txt`, then runs the unit tests and `python -m conformance`.
- `progress-check` ([.github/workflows/progress-check.yml](.github/workflows/progress-check.yml)): on every pull request and push to `main`. It runs `python3 scripts/progress_report.py --check`.
- `secret-scan` ([.github/workflows/secret-scan.yml](.github/workflows/secret-scan.yml)): on every pull request, push to `main` and manual dispatch. It downloads a pinned gitleaks release, verifies it against the release checksums and scans the full git history; any finding fails the job.
- `commit-message-check` ([.github/workflows/commit-message-check.yml](.github/workflows/commit-message-check.yml)): on every pull request. It tests the checker, then rejects any commit in the pull request whose message carries an AI session trailer or session link.
- `readme-check` ([.github/workflows/readme-check.yml](.github/workflows/readme-check.yml)): on every pull request and push to `main`. It tests the checker, then runs `python3 scripts/check_readme.py README.md`.

All checks are software and simulation only (DEP-004). A passing report means the implemented checks passed for this fixture set; it is not an acceptance decision.

## 12. Git Workflow and Review

Changes reach `main` through pull requests. The `commit-message-check` workflow rejects commit messages that carry an AI session trailer or session link; no other commit or pull request convention is written down or enforced in this repository: there is no pull request template or contribution guide. Past pull requests use Conventional Commits style subjects such as `docs(sim): ...`; that is observed practice, not an enforced rule. The Kritva commit standard has not been formally adopted for this repository (see PD-019 in kritva-program). Which checks are required before merge is a repository setting and is not recorded here.

## 13. Safety and Security

All work here is software and simulation only. Nothing in this repository is physical or safety validation (DEP-004): software tests, contracts and simulation evidence do not prove physical safety.

Vulnerability reporting route: see [SECURITY.md](SECURITY.md). GitHub private vulnerability reporting is enabled for this repository (checked 22 December 2026) and is the first route; an end-to-end submission has not been tested. SECURITY.md gives the fallback for reporters who cannot use it. Do not post details of an unfixed vulnerability in a public issue or pull request.

Secrets: the suite and the workflows need no credentials. Never commit tokens, keys or other secrets. The `secret-scan` workflow (section 11) scans the full git history for them.

## 14. Release and Versioning

No tag or release exists (checked 2026-12-15). Both contracts are version 1.0.x and carry their own versioning and compatibility rules (record contract section 9, artifact contract section 8). The conformance report has its own `report_version` ([conformance/README.md](conformance/README.md)). There is no changelog.

## 15. Ownership and Escalation

The project owner owns this repository and decides acceptance in kritva-program. Raise a blocker as an issue in this repository, or at program level in kritva-program.

## 16. Related Repositories and References

- [kritva-program](https://github.com/KritvaOS/kritva-program): decisions (D-206, D-208), baseline and program status.
- [kritva-motion](https://github.com/KritvaOS/kritva-motion): Motion S1 simulator and input journal.
- [kritva-sense](https://github.com/KritvaOS/kritva-sense): Sense data generation and frame-graph validation.
- [kritvaos-community](https://github.com/KritvaOS/kritvaos-community): simulated transport and mock hardware; owner of the scenario record exporter for the simulated slice (section 1).
- [kritva-sdk](https://github.com/KritvaOS/kritva-sdk): planned downstream SDK adapter.
- [kritva-standard](https://github.com/KritvaOS/kritva-standard): README standard and its checker.

## 17. License

Apache License 2.0. See [LICENSE](LICENSE).

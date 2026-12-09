"""KOS-SIM-004 contract conformance suite for the SIM-owned contracts (simulation only).

It checks the scenario record contract (KOS-SIM-002) and the artifact manifest contract (KOS-SIM-003)
against reference fixtures. It validates contracts only.
"""
SCOPE = ("KOS-SIM contract and fixture conformance results, contracts only. This report does not establish "
         "simulator-backend correctness, physical-hardware equivalence, safety validation, producer "
         "authenticity or the acceptance of any task. A pass means the implemented checks passed for this "
         "fixture set; it is not proof of exhaustive correctness. Simulation evidence only (DEP-004).")
REPORT_VERSION = "1.0"
# Stages run in this order; a fixture stops at the first stage it fails and later stages never run.
STAGES = ("parse", "schema", "rules")
